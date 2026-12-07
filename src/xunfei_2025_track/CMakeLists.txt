cmake_minimum_required(VERSION 3.0.2)
project(xunfei_2025_track)

find_package(catkin REQUIRED)

catkin_package()

install(DIRECTORY launch worlds models urdf rviz maps docs
        DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION})

catkin_install_python(PROGRAMS scripts/spawn_boards.py
        DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION})
