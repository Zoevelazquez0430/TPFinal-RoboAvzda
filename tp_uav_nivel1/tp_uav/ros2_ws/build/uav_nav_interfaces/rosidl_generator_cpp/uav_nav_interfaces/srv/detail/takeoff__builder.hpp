// generated from rosidl_generator_cpp/resource/idl__builder.hpp.em
// with input from uav_nav_interfaces:srv/Takeoff.idl
// generated code does not contain a copyright notice

#ifndef UAV_NAV_INTERFACES__SRV__DETAIL__TAKEOFF__BUILDER_HPP_
#define UAV_NAV_INTERFACES__SRV__DETAIL__TAKEOFF__BUILDER_HPP_

#include <algorithm>
#include <utility>

#include "uav_nav_interfaces/srv/detail/takeoff__struct.hpp"
#include "rosidl_runtime_cpp/message_initialization.hpp"


namespace uav_nav_interfaces
{

namespace srv
{

namespace builder
{

class Init_Takeoff_Request_duration
{
public:
  explicit Init_Takeoff_Request_duration(::uav_nav_interfaces::srv::Takeoff_Request & msg)
  : msg_(msg)
  {}
  ::uav_nav_interfaces::srv::Takeoff_Request duration(::uav_nav_interfaces::srv::Takeoff_Request::_duration_type arg)
  {
    msg_.duration = std::move(arg);
    return std::move(msg_);
  }

private:
  ::uav_nav_interfaces::srv::Takeoff_Request msg_;
};

class Init_Takeoff_Request_height
{
public:
  Init_Takeoff_Request_height()
  : msg_(::rosidl_runtime_cpp::MessageInitialization::SKIP)
  {}
  Init_Takeoff_Request_duration height(::uav_nav_interfaces::srv::Takeoff_Request::_height_type arg)
  {
    msg_.height = std::move(arg);
    return Init_Takeoff_Request_duration(msg_);
  }

private:
  ::uav_nav_interfaces::srv::Takeoff_Request msg_;
};

}  // namespace builder

}  // namespace srv

template<typename MessageType>
auto build();

template<>
inline
auto build<::uav_nav_interfaces::srv::Takeoff_Request>()
{
  return uav_nav_interfaces::srv::builder::Init_Takeoff_Request_height();
}

}  // namespace uav_nav_interfaces


namespace uav_nav_interfaces
{

namespace srv
{

namespace builder
{

class Init_Takeoff_Response_message
{
public:
  explicit Init_Takeoff_Response_message(::uav_nav_interfaces::srv::Takeoff_Response & msg)
  : msg_(msg)
  {}
  ::uav_nav_interfaces::srv::Takeoff_Response message(::uav_nav_interfaces::srv::Takeoff_Response::_message_type arg)
  {
    msg_.message = std::move(arg);
    return std::move(msg_);
  }

private:
  ::uav_nav_interfaces::srv::Takeoff_Response msg_;
};

class Init_Takeoff_Response_success
{
public:
  Init_Takeoff_Response_success()
  : msg_(::rosidl_runtime_cpp::MessageInitialization::SKIP)
  {}
  Init_Takeoff_Response_message success(::uav_nav_interfaces::srv::Takeoff_Response::_success_type arg)
  {
    msg_.success = std::move(arg);
    return Init_Takeoff_Response_message(msg_);
  }

private:
  ::uav_nav_interfaces::srv::Takeoff_Response msg_;
};

}  // namespace builder

}  // namespace srv

template<typename MessageType>
auto build();

template<>
inline
auto build<::uav_nav_interfaces::srv::Takeoff_Response>()
{
  return uav_nav_interfaces::srv::builder::Init_Takeoff_Response_success();
}

}  // namespace uav_nav_interfaces

#endif  // UAV_NAV_INTERFACES__SRV__DETAIL__TAKEOFF__BUILDER_HPP_
