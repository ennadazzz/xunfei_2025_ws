# toplevel CMakeLists.txt for a catkin workspace
# (same content as /opt/ros/noetic/share/catkin/cmake/toplevel.cmake)
cmake_minimum_required(VERSION 3.0.2)
project(Project)
set(CATKIN_TOPLEVEL TRUE)
find_package(catkin REQUIRED)
catkin_workspace()
