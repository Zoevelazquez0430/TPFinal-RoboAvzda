// generated from rosidl_generator_c/resource/idl__struct.h.em
// with input from uav_nav_interfaces:srv/GoTo.idl
// generated code does not contain a copyright notice

#ifndef UAV_NAV_INTERFACES__SRV__DETAIL__GO_TO__STRUCT_H_
#define UAV_NAV_INTERFACES__SRV__DETAIL__GO_TO__STRUCT_H_

#ifdef __cplusplus
extern "C"
{
#endif

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>


// Constants defined in the message

// Include directives for member types
// Member 'goal'
#include "geometry_msgs/msg/detail/point__struct.h"

/// Struct defined in srv/GoTo in the package uav_nav_interfaces.
typedef struct uav_nav_interfaces__srv__GoTo_Request
{
  geometry_msgs__msg__Point goal;
  float duration;
} uav_nav_interfaces__srv__GoTo_Request;

// Struct for a sequence of uav_nav_interfaces__srv__GoTo_Request.
typedef struct uav_nav_interfaces__srv__GoTo_Request__Sequence
{
  uav_nav_interfaces__srv__GoTo_Request * data;
  /// The number of valid items in data
  size_t size;
  /// The number of allocated items in data
  size_t capacity;
} uav_nav_interfaces__srv__GoTo_Request__Sequence;


// Constants defined in the message

// Include directives for member types
// Member 'message'
#include "rosidl_runtime_c/string.h"

/// Struct defined in srv/GoTo in the package uav_nav_interfaces.
typedef struct uav_nav_interfaces__srv__GoTo_Response
{
  bool success;
  rosidl_runtime_c__String message;
} uav_nav_interfaces__srv__GoTo_Response;

// Struct for a sequence of uav_nav_interfaces__srv__GoTo_Response.
typedef struct uav_nav_interfaces__srv__GoTo_Response__Sequence
{
  uav_nav_interfaces__srv__GoTo_Response * data;
  /// The number of valid items in data
  size_t size;
  /// The number of allocated items in data
  size_t capacity;
} uav_nav_interfaces__srv__GoTo_Response__Sequence;

#ifdef __cplusplus
}
#endif

#endif  // UAV_NAV_INTERFACES__SRV__DETAIL__GO_TO__STRUCT_H_
