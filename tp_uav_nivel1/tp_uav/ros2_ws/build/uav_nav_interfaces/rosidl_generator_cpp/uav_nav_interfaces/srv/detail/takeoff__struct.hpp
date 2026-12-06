// generated from rosidl_generator_cpp/resource/idl__struct.hpp.em
// with input from uav_nav_interfaces:srv/Takeoff.idl
// generated code does not contain a copyright notice

#ifndef UAV_NAV_INTERFACES__SRV__DETAIL__TAKEOFF__STRUCT_HPP_
#define UAV_NAV_INTERFACES__SRV__DETAIL__TAKEOFF__STRUCT_HPP_

#include <algorithm>
#include <array>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include "rosidl_runtime_cpp/bounded_vector.hpp"
#include "rosidl_runtime_cpp/message_initialization.hpp"


#ifndef _WIN32
# define DEPRECATED__uav_nav_interfaces__srv__Takeoff_Request __attribute__((deprecated))
#else
# define DEPRECATED__uav_nav_interfaces__srv__Takeoff_Request __declspec(deprecated)
#endif

namespace uav_nav_interfaces
{

namespace srv
{

// message struct
template<class ContainerAllocator>
struct Takeoff_Request_
{
  using Type = Takeoff_Request_<ContainerAllocator>;

  explicit Takeoff_Request_(rosidl_runtime_cpp::MessageInitialization _init = rosidl_runtime_cpp::MessageInitialization::ALL)
  {
    if (rosidl_runtime_cpp::MessageInitialization::ALL == _init ||
      rosidl_runtime_cpp::MessageInitialization::ZERO == _init)
    {
      this->height = 0.0f;
      this->duration = 0.0f;
    }
  }

  explicit Takeoff_Request_(const ContainerAllocator & _alloc, rosidl_runtime_cpp::MessageInitialization _init = rosidl_runtime_cpp::MessageInitialization::ALL)
  {
    (void)_alloc;
    if (rosidl_runtime_cpp::MessageInitialization::ALL == _init ||
      rosidl_runtime_cpp::MessageInitialization::ZERO == _init)
    {
      this->height = 0.0f;
      this->duration = 0.0f;
    }
  }

  // field types and members
  using _height_type =
    float;
  _height_type height;
  using _duration_type =
    float;
  _duration_type duration;

  // setters for named parameter idiom
  Type & set__height(
    const float & _arg)
  {
    this->height = _arg;
    return *this;
  }
  Type & set__duration(
    const float & _arg)
  {
    this->duration = _arg;
    return *this;
  }

  // constant declarations

  // pointer types
  using RawPtr =
    uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator> *;
  using ConstRawPtr =
    const uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator> *;
  using SharedPtr =
    std::shared_ptr<uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator>>;
  using ConstSharedPtr =
    std::shared_ptr<uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator> const>;

  template<typename Deleter = std::default_delete<
      uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator>>>
  using UniquePtrWithDeleter =
    std::unique_ptr<uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator>, Deleter>;

  using UniquePtr = UniquePtrWithDeleter<>;

  template<typename Deleter = std::default_delete<
      uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator>>>
  using ConstUniquePtrWithDeleter =
    std::unique_ptr<uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator> const, Deleter>;
  using ConstUniquePtr = ConstUniquePtrWithDeleter<>;

  using WeakPtr =
    std::weak_ptr<uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator>>;
  using ConstWeakPtr =
    std::weak_ptr<uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator> const>;

  // pointer types similar to ROS 1, use SharedPtr / ConstSharedPtr instead
  // NOTE: Can't use 'using' here because GNU C++ can't parse attributes properly
  typedef DEPRECATED__uav_nav_interfaces__srv__Takeoff_Request
    std::shared_ptr<uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator>>
    Ptr;
  typedef DEPRECATED__uav_nav_interfaces__srv__Takeoff_Request
    std::shared_ptr<uav_nav_interfaces::srv::Takeoff_Request_<ContainerAllocator> const>
    ConstPtr;

  // comparison operators
  bool operator==(const Takeoff_Request_ & other) const
  {
    if (this->height != other.height) {
      return false;
    }
    if (this->duration != other.duration) {
      return false;
    }
    return true;
  }
  bool operator!=(const Takeoff_Request_ & other) const
  {
    return !this->operator==(other);
  }
};  // struct Takeoff_Request_

// alias to use template instance with default allocator
using Takeoff_Request =
  uav_nav_interfaces::srv::Takeoff_Request_<std::allocator<void>>;

// constant definitions

}  // namespace srv

}  // namespace uav_nav_interfaces


#ifndef _WIN32
# define DEPRECATED__uav_nav_interfaces__srv__Takeoff_Response __attribute__((deprecated))
#else
# define DEPRECATED__uav_nav_interfaces__srv__Takeoff_Response __declspec(deprecated)
#endif

namespace uav_nav_interfaces
{

namespace srv
{

// message struct
template<class ContainerAllocator>
struct Takeoff_Response_
{
  using Type = Takeoff_Response_<ContainerAllocator>;

  explicit Takeoff_Response_(rosidl_runtime_cpp::MessageInitialization _init = rosidl_runtime_cpp::MessageInitialization::ALL)
  {
    if (rosidl_runtime_cpp::MessageInitialization::ALL == _init ||
      rosidl_runtime_cpp::MessageInitialization::ZERO == _init)
    {
      this->success = false;
      this->message = "";
    }
  }

  explicit Takeoff_Response_(const ContainerAllocator & _alloc, rosidl_runtime_cpp::MessageInitialization _init = rosidl_runtime_cpp::MessageInitialization::ALL)
  : message(_alloc)
  {
    if (rosidl_runtime_cpp::MessageInitialization::ALL == _init ||
      rosidl_runtime_cpp::MessageInitialization::ZERO == _init)
    {
      this->success = false;
      this->message = "";
    }
  }

  // field types and members
  using _success_type =
    bool;
  _success_type success;
  using _message_type =
    std::basic_string<char, std::char_traits<char>, typename std::allocator_traits<ContainerAllocator>::template rebind_alloc<char>>;
  _message_type message;

  // setters for named parameter idiom
  Type & set__success(
    const bool & _arg)
  {
    this->success = _arg;
    return *this;
  }
  Type & set__message(
    const std::basic_string<char, std::char_traits<char>, typename std::allocator_traits<ContainerAllocator>::template rebind_alloc<char>> & _arg)
  {
    this->message = _arg;
    return *this;
  }

  // constant declarations

  // pointer types
  using RawPtr =
    uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator> *;
  using ConstRawPtr =
    const uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator> *;
  using SharedPtr =
    std::shared_ptr<uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator>>;
  using ConstSharedPtr =
    std::shared_ptr<uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator> const>;

  template<typename Deleter = std::default_delete<
      uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator>>>
  using UniquePtrWithDeleter =
    std::unique_ptr<uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator>, Deleter>;

  using UniquePtr = UniquePtrWithDeleter<>;

  template<typename Deleter = std::default_delete<
      uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator>>>
  using ConstUniquePtrWithDeleter =
    std::unique_ptr<uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator> const, Deleter>;
  using ConstUniquePtr = ConstUniquePtrWithDeleter<>;

  using WeakPtr =
    std::weak_ptr<uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator>>;
  using ConstWeakPtr =
    std::weak_ptr<uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator> const>;

  // pointer types similar to ROS 1, use SharedPtr / ConstSharedPtr instead
  // NOTE: Can't use 'using' here because GNU C++ can't parse attributes properly
  typedef DEPRECATED__uav_nav_interfaces__srv__Takeoff_Response
    std::shared_ptr<uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator>>
    Ptr;
  typedef DEPRECATED__uav_nav_interfaces__srv__Takeoff_Response
    std::shared_ptr<uav_nav_interfaces::srv::Takeoff_Response_<ContainerAllocator> const>
    ConstPtr;

  // comparison operators
  bool operator==(const Takeoff_Response_ & other) const
  {
    if (this->success != other.success) {
      return false;
    }
    if (this->message != other.message) {
      return false;
    }
    return true;
  }
  bool operator!=(const Takeoff_Response_ & other) const
  {
    return !this->operator==(other);
  }
};  // struct Takeoff_Response_

// alias to use template instance with default allocator
using Takeoff_Response =
  uav_nav_interfaces::srv::Takeoff_Response_<std::allocator<void>>;

// constant definitions

}  // namespace srv

}  // namespace uav_nav_interfaces

namespace uav_nav_interfaces
{

namespace srv
{

struct Takeoff
{
  using Request = uav_nav_interfaces::srv::Takeoff_Request;
  using Response = uav_nav_interfaces::srv::Takeoff_Response;
};

}  // namespace srv

}  // namespace uav_nav_interfaces

#endif  // UAV_NAV_INTERFACES__SRV__DETAIL__TAKEOFF__STRUCT_HPP_
