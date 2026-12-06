// generated from rosidl_generator_cpp/resource/idl__traits.hpp.em
// with input from uav_nav_interfaces:srv/GoTo.idl
// generated code does not contain a copyright notice

#ifndef UAV_NAV_INTERFACES__SRV__DETAIL__GO_TO__TRAITS_HPP_
#define UAV_NAV_INTERFACES__SRV__DETAIL__GO_TO__TRAITS_HPP_

#include <stdint.h>

#include <sstream>
#include <string>
#include <type_traits>

#include "uav_nav_interfaces/srv/detail/go_to__struct.hpp"
#include "rosidl_runtime_cpp/traits.hpp"

// Include directives for member types
// Member 'goal'
#include "geometry_msgs/msg/detail/point__traits.hpp"

namespace uav_nav_interfaces
{

namespace srv
{

inline void to_flow_style_yaml(
  const GoTo_Request & msg,
  std::ostream & out)
{
  out << "{";
  // member: goal
  {
    out << "goal: ";
    to_flow_style_yaml(msg.goal, out);
    out << ", ";
  }

  // member: duration
  {
    out << "duration: ";
    rosidl_generator_traits::value_to_yaml(msg.duration, out);
  }
  out << "}";
}  // NOLINT(readability/fn_size)

inline void to_block_style_yaml(
  const GoTo_Request & msg,
  std::ostream & out, size_t indentation = 0)
{
  // member: goal
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "goal:\n";
    to_block_style_yaml(msg.goal, out, indentation + 2);
  }

  // member: duration
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "duration: ";
    rosidl_generator_traits::value_to_yaml(msg.duration, out);
    out << "\n";
  }
}  // NOLINT(readability/fn_size)

inline std::string to_yaml(const GoTo_Request & msg, bool use_flow_style = false)
{
  std::ostringstream out;
  if (use_flow_style) {
    to_flow_style_yaml(msg, out);
  } else {
    to_block_style_yaml(msg, out);
  }
  return out.str();
}

}  // namespace srv

}  // namespace uav_nav_interfaces

namespace rosidl_generator_traits
{

[[deprecated("use uav_nav_interfaces::srv::to_block_style_yaml() instead")]]
inline void to_yaml(
  const uav_nav_interfaces::srv::GoTo_Request & msg,
  std::ostream & out, size_t indentation = 0)
{
  uav_nav_interfaces::srv::to_block_style_yaml(msg, out, indentation);
}

[[deprecated("use uav_nav_interfaces::srv::to_yaml() instead")]]
inline std::string to_yaml(const uav_nav_interfaces::srv::GoTo_Request & msg)
{
  return uav_nav_interfaces::srv::to_yaml(msg);
}

template<>
inline const char * data_type<uav_nav_interfaces::srv::GoTo_Request>()
{
  return "uav_nav_interfaces::srv::GoTo_Request";
}

template<>
inline const char * name<uav_nav_interfaces::srv::GoTo_Request>()
{
  return "uav_nav_interfaces/srv/GoTo_Request";
}

template<>
struct has_fixed_size<uav_nav_interfaces::srv::GoTo_Request>
  : std::integral_constant<bool, has_fixed_size<geometry_msgs::msg::Point>::value> {};

template<>
struct has_bounded_size<uav_nav_interfaces::srv::GoTo_Request>
  : std::integral_constant<bool, has_bounded_size<geometry_msgs::msg::Point>::value> {};

template<>
struct is_message<uav_nav_interfaces::srv::GoTo_Request>
  : std::true_type {};

}  // namespace rosidl_generator_traits

namespace uav_nav_interfaces
{

namespace srv
{

inline void to_flow_style_yaml(
  const GoTo_Response & msg,
  std::ostream & out)
{
  out << "{";
  // member: success
  {
    out << "success: ";
    rosidl_generator_traits::value_to_yaml(msg.success, out);
    out << ", ";
  }

  // member: message
  {
    out << "message: ";
    rosidl_generator_traits::value_to_yaml(msg.message, out);
  }
  out << "}";
}  // NOLINT(readability/fn_size)

inline void to_block_style_yaml(
  const GoTo_Response & msg,
  std::ostream & out, size_t indentation = 0)
{
  // member: success
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "success: ";
    rosidl_generator_traits::value_to_yaml(msg.success, out);
    out << "\n";
  }

  // member: message
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "message: ";
    rosidl_generator_traits::value_to_yaml(msg.message, out);
    out << "\n";
  }
}  // NOLINT(readability/fn_size)

inline std::string to_yaml(const GoTo_Response & msg, bool use_flow_style = false)
{
  std::ostringstream out;
  if (use_flow_style) {
    to_flow_style_yaml(msg, out);
  } else {
    to_block_style_yaml(msg, out);
  }
  return out.str();
}

}  // namespace srv

}  // namespace uav_nav_interfaces

namespace rosidl_generator_traits
{

[[deprecated("use uav_nav_interfaces::srv::to_block_style_yaml() instead")]]
inline void to_yaml(
  const uav_nav_interfaces::srv::GoTo_Response & msg,
  std::ostream & out, size_t indentation = 0)
{
  uav_nav_interfaces::srv::to_block_style_yaml(msg, out, indentation);
}

[[deprecated("use uav_nav_interfaces::srv::to_yaml() instead")]]
inline std::string to_yaml(const uav_nav_interfaces::srv::GoTo_Response & msg)
{
  return uav_nav_interfaces::srv::to_yaml(msg);
}

template<>
inline const char * data_type<uav_nav_interfaces::srv::GoTo_Response>()
{
  return "uav_nav_interfaces::srv::GoTo_Response";
}

template<>
inline const char * name<uav_nav_interfaces::srv::GoTo_Response>()
{
  return "uav_nav_interfaces/srv/GoTo_Response";
}

template<>
struct has_fixed_size<uav_nav_interfaces::srv::GoTo_Response>
  : std::integral_constant<bool, false> {};

template<>
struct has_bounded_size<uav_nav_interfaces::srv::GoTo_Response>
  : std::integral_constant<bool, false> {};

template<>
struct is_message<uav_nav_interfaces::srv::GoTo_Response>
  : std::true_type {};

}  // namespace rosidl_generator_traits

namespace rosidl_generator_traits
{

template<>
inline const char * data_type<uav_nav_interfaces::srv::GoTo>()
{
  return "uav_nav_interfaces::srv::GoTo";
}

template<>
inline const char * name<uav_nav_interfaces::srv::GoTo>()
{
  return "uav_nav_interfaces/srv/GoTo";
}

template<>
struct has_fixed_size<uav_nav_interfaces::srv::GoTo>
  : std::integral_constant<
    bool,
    has_fixed_size<uav_nav_interfaces::srv::GoTo_Request>::value &&
    has_fixed_size<uav_nav_interfaces::srv::GoTo_Response>::value
  >
{
};

template<>
struct has_bounded_size<uav_nav_interfaces::srv::GoTo>
  : std::integral_constant<
    bool,
    has_bounded_size<uav_nav_interfaces::srv::GoTo_Request>::value &&
    has_bounded_size<uav_nav_interfaces::srv::GoTo_Response>::value
  >
{
};

template<>
struct is_service<uav_nav_interfaces::srv::GoTo>
  : std::true_type
{
};

template<>
struct is_service_request<uav_nav_interfaces::srv::GoTo_Request>
  : std::true_type
{
};

template<>
struct is_service_response<uav_nav_interfaces::srv::GoTo_Response>
  : std::true_type
{
};

}  // namespace rosidl_generator_traits

#endif  // UAV_NAV_INTERFACES__SRV__DETAIL__GO_TO__TRAITS_HPP_
