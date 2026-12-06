# generated from rosidl_cmake/cmake/rosidl_cmake_aggregate_target-extras.cmake.in

# Create a convenience aggregate target uav_nav_interfaces::uav_nav_interfaces
# that links all generated interface targets, so downstream packages can use
# a single modern CMake target name instead of ${uav_nav_interfaces_TARGETS}.
if(uav_nav_interfaces_TARGETS AND NOT TARGET uav_nav_interfaces::uav_nav_interfaces)
  add_library(uav_nav_interfaces::uav_nav_interfaces INTERFACE IMPORTED)
  set_target_properties(uav_nav_interfaces::uav_nav_interfaces PROPERTIES
    INTERFACE_LINK_LIBRARIES "${uav_nav_interfaces_TARGETS}")
endif()
