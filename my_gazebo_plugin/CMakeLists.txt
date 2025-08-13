cmake_minimum_required(VERSION 3.22 FATAL_ERROR)
project(my_gazebo_plugin)

# ⚠️ Strongly recommended for compiling Gazebo plugins
add_compile_options(-Wall -Wextra -Wpedantic)

# ✅ Required for ROS 2 package management
find_package(ament_cmake REQUIRED)

# ✅ Find Gazebo Harmonic libraries (correct versions for ROS 2 Jazzy)
find_package(gz-plugin2 REQUIRED COMPONENTS register)
find_package(gz-sim8 REQUIRED)
find_package(gz-common5 REQUIRED)
find_package(gz-transport13 REQUIRED)
find_package(gz-msgs10 REQUIRED)
find_package(gz-math7 REQUIRED)

# ✅ ROS-Gazebo bridge (correct package name)
find_package(ros_gz REQUIRED)

# ✅ Create plugin shared library
add_library(MagneticPlugin SHARED src/MagneticPlugin.cc)
set_property(TARGET MagneticPlugin PROPERTY CXX_STANDARD 17)

# ✅ Include directories
target_include_directories(MagneticPlugin PRIVATE
    ${gz-plugin2_INCLUDE_DIRS}
    ${gz-sim8_INCLUDE_DIRS}
    ${gz-common5_INCLUDE_DIRS}
    ${gz-transport13_INCLUDE_DIRS}
    ${gz-msgs10_INCLUDE_DIRS}
    ${gz-math7_INCLUDE_DIRS}
)

# ✅ Link necessary libraries (correct library names)
target_link_libraries(MagneticPlugin
    PRIVATE gz-plugin2::gz-plugin2
    PRIVATE gz-sim8::gz-sim8
    PRIVATE gz-common5::gz-common5
    PRIVATE gz-transport13::gz-transport13
    PRIVATE gz-msgs10::gz-msgs10
    PRIVATE gz-math7::gz-math7
)

# ✅ Install the library so Gazebo can find it
install(TARGETS MagneticPlugin
    LIBRARY DESTINATION lib
    ARCHIVE DESTINATION lib
    RUNTIME DESTINATION bin
)

# ✅ Export plugin XML if you have one
# install(FILES plugins.xml
#     DESTINATION share/${PROJECT_NAME}
# )

# ✅ Allow ament tools to work
ament_package()