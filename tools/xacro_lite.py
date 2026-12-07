#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tiny xacro expander + URDF checker (no ROS installation required).

Supports exactly the subset used by xunfei_ucar_demo.urdf.xacro:
  <xacro:property>, <xacro:macro>, <xacro:NAME .../> calls and ${expr}
substitution.  Validation aid, not a xacro replacement.

Usage: python xacro_lite.py <in.xacro> <out.urdf>
"""
import os
import re
import sys
import copy
import xml.etree.ElementTree as ET

NS = "{http://www.ros.org/wiki/xacro}"


def local(tag):
    return tag.split("}")[-1]


def is_xacro(el, name=None):
    t = el.tag
    if not (t.startswith(NS) or t.startswith("xacro:")):
        return False
    return name is None or local(t) == name


def subst(text, env):
    if not text or "${" not in text:
        return text

    scope = {}
    for k, v in env.items():
        try:
            scope[k] = float(v)
        except (TypeError, ValueError):
            scope[k] = v

    def repl(m):
        expr = m.group(1).strip()
        if re.fullmatch(r"[A-Za-z_]\w*", expr) and expr in env:
            return str(env[expr])
        val = eval(expr, {"__builtins__": {}}, scope)  # noqa: S307 - trusted input
        return ("%g" % val) if isinstance(val, float) else str(val)

    return re.sub(r"\$\{([^}]*)\}", repl, text)


class Expander:
    def __init__(self):
        self.props = {}
        self.macros = {}

    def nodes(self, el, env):
        """Return a list of expanded elements for one source element."""
        env = dict(self.props, **env)
        if is_xacro(el, "property"):
            value = el.get("value")
            if value is None and el.text:
                value = el.text
            self.props[el.get("name")] = subst(value, env)
            return []
        if is_xacro(el, "macro"):
            self.macros[el.get("name")] = (
                (el.get("params") or "").split(), copy.deepcopy(el))
            return []

        if is_xacro(el):
            name = local(el.tag)
            if name not in self.macros:
                raise RuntimeError("unknown xacro macro %r" % name)
            params, body = self.macros[name]
            call_env = dict(env)
            for p in params:
                if p not in el.attrib:
                    raise RuntimeError("macro %s: missing param %s" % (name, p))
                call_env[p] = subst(el.get(p), env)
            out = []
            for child in list(body):
                out.extend(self.nodes(child, call_env))
            return out

        new = ET.Element(el.tag, {k: subst(v, env) for k, v in el.attrib.items()})
        if el.text and el.text.strip():
            new.text = subst(el.text, env)
        for child in list(el):
            for res in self.nodes(child, env):
                new.append(res)
        return [new]


def main():
    src, dst = sys.argv[1], sys.argv[2]
    root = ET.parse(src).getroot()
    exp = Expander()
    children = []
    for child in list(root):
        children.extend(exp.nodes(child, {}))

    out = ET.Element("robot", {k: v for k, v in root.attrib.items() if "xacro" not in k})
    out.extend(children)
    ET.indent(out, space="  ")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    ET.ElementTree(out).write(dst, encoding="utf-8", xml_declaration=True)
    print("expanded ->", dst)

    links = {l.get("name"): l for l in out.findall("link")}
    joints = out.findall("joint")
    print("links:", len(links), "joints:", len(joints))

    errors = []
    children_of = {}
    for j in joints:
        p = j.find("parent").get("link")
        c = j.find("child").get("link")
        if p not in links:
            errors.append("joint %s: parent %s undefined" % (j.get("name"), p))
        if c not in links:
            errors.append("joint %s: child %s undefined" % (j.get("name"), c))
        if c in children_of:
            errors.append("link %s has two parent joints" % c)
        children_of[c] = p

    roots = set(links) - set(children_of)
    if len(roots) != 1:
        errors.append("expected exactly one root link, got %s" % roots)
    if len(joints) != len(links) - 1:
        errors.append("joint count %d != links-1 %d (cycle or disconnected)"
                      % (len(joints), len(links) - 1))

    for name, l in links.items():
        inert = l.find("inertial")
        if inert is None:
            errors.append("link %s has no inertial" % name)
            continue
        m = inert.find("mass")
        if m is None or float(m.get("value")) <= 0:
            errors.append("link %s: bad mass" % name)
        i = inert.find("inertia")
        if i is None:
            errors.append("link %s: no inertia" % name)
            continue
        ixx, iyy, izz = (float(i.get(k)) for k in ("ixx", "iyy", "izz"))
        if min(ixx, iyy, izz) <= 0:
            errors.append("link %s: non-positive inertia" % name)
        elif not (ixx + iyy >= izz and iyy + izz >= ixx and izz + ixx >= iyy):
            errors.append("link %s: inertia violates triangle inequality" % name)

    for el in out.iter():
        for k, v in el.attrib.items():
            if v.startswith("package://"):
                errors.append("unresolved package:// path %s" % v)

    print("\nURDF check:", "OK" if not errors else "%d problems" % len(errors))
    for e in errors:
        print(" X", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
