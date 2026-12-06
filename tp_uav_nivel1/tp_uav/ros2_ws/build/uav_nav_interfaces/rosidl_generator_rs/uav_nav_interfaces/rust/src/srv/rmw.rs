#[cfg(feature = "serde")]
use serde::{Deserialize, Serialize};



#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__Takeoff_Request() -> *const std::ffi::c_void;
}

#[link(name = "uav_nav_interfaces__rosidl_generator_c")]
extern "C" {
    fn uav_nav_interfaces__srv__Takeoff_Request__init(msg: *mut Takeoff_Request) -> bool;
    fn uav_nav_interfaces__srv__Takeoff_Request__Sequence__init(seq: *mut rosidl_runtime_rs::Sequence<Takeoff_Request>, size: usize) -> bool;
    fn uav_nav_interfaces__srv__Takeoff_Request__Sequence__fini(seq: *mut rosidl_runtime_rs::Sequence<Takeoff_Request>);
    fn uav_nav_interfaces__srv__Takeoff_Request__Sequence__copy(in_seq: &rosidl_runtime_rs::Sequence<Takeoff_Request>, out_seq: *mut rosidl_runtime_rs::Sequence<Takeoff_Request>) -> bool;
}

// Corresponds to uav_nav_interfaces__srv__Takeoff_Request
#[cfg_attr(feature = "serde", derive(Deserialize, Serialize))]


// This struct is not documented.
#[allow(missing_docs)]

#[allow(non_camel_case_types)]
#[repr(C)]
#[derive(Clone, Debug, PartialEq, PartialOrd)]
pub struct Takeoff_Request {

    // This member is not documented.
    #[allow(missing_docs)]
    pub height: f32,


    // This member is not documented.
    #[allow(missing_docs)]
    pub duration: f32,

}



impl Default for Takeoff_Request {
  fn default() -> Self {
    unsafe {
      let mut msg = std::mem::zeroed();
      if !uav_nav_interfaces__srv__Takeoff_Request__init(&mut msg as *mut _) {
        panic!("Call to uav_nav_interfaces__srv__Takeoff_Request__init() failed");
      }
      msg
    }
  }
}

impl rosidl_runtime_rs::SequenceAlloc for Takeoff_Request {
  fn sequence_init(seq: &mut rosidl_runtime_rs::Sequence<Self>, size: usize) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Takeoff_Request__Sequence__init(seq as *mut _, size) }
  }
  fn sequence_fini(seq: &mut rosidl_runtime_rs::Sequence<Self>) {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Takeoff_Request__Sequence__fini(seq as *mut _) }
  }
  fn sequence_copy(in_seq: &rosidl_runtime_rs::Sequence<Self>, out_seq: &mut rosidl_runtime_rs::Sequence<Self>) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Takeoff_Request__Sequence__copy(in_seq, out_seq as *mut _) }
  }
}

impl rosidl_runtime_rs::Message for Takeoff_Request {
  type RmwMsg = Self;
  fn into_rmw_message(msg_cow: std::borrow::Cow<'_, Self>) -> std::borrow::Cow<'_, Self::RmwMsg> { msg_cow }
  fn from_rmw_message(msg: Self::RmwMsg) -> Self { msg }
}

impl rosidl_runtime_rs::RmwMessage for Takeoff_Request where Self: Sized {
  const TYPE_NAME: &'static str = "uav_nav_interfaces/srv/Takeoff_Request";
  fn get_type_support() -> *const std::ffi::c_void {
    // SAFETY: No preconditions for this function.
    unsafe { rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__Takeoff_Request() }
  }
}


#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__Takeoff_Response() -> *const std::ffi::c_void;
}

#[link(name = "uav_nav_interfaces__rosidl_generator_c")]
extern "C" {
    fn uav_nav_interfaces__srv__Takeoff_Response__init(msg: *mut Takeoff_Response) -> bool;
    fn uav_nav_interfaces__srv__Takeoff_Response__Sequence__init(seq: *mut rosidl_runtime_rs::Sequence<Takeoff_Response>, size: usize) -> bool;
    fn uav_nav_interfaces__srv__Takeoff_Response__Sequence__fini(seq: *mut rosidl_runtime_rs::Sequence<Takeoff_Response>);
    fn uav_nav_interfaces__srv__Takeoff_Response__Sequence__copy(in_seq: &rosidl_runtime_rs::Sequence<Takeoff_Response>, out_seq: *mut rosidl_runtime_rs::Sequence<Takeoff_Response>) -> bool;
}

// Corresponds to uav_nav_interfaces__srv__Takeoff_Response
#[cfg_attr(feature = "serde", derive(Deserialize, Serialize))]


// This struct is not documented.
#[allow(missing_docs)]

#[allow(non_camel_case_types)]
#[repr(C)]
#[derive(Clone, Debug, PartialEq, PartialOrd)]
pub struct Takeoff_Response {

    // This member is not documented.
    #[allow(missing_docs)]
    pub success: bool,


    // This member is not documented.
    #[allow(missing_docs)]
    pub message: rosidl_runtime_rs::String,

}



impl Default for Takeoff_Response {
  fn default() -> Self {
    unsafe {
      let mut msg = std::mem::zeroed();
      if !uav_nav_interfaces__srv__Takeoff_Response__init(&mut msg as *mut _) {
        panic!("Call to uav_nav_interfaces__srv__Takeoff_Response__init() failed");
      }
      msg
    }
  }
}

impl rosidl_runtime_rs::SequenceAlloc for Takeoff_Response {
  fn sequence_init(seq: &mut rosidl_runtime_rs::Sequence<Self>, size: usize) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Takeoff_Response__Sequence__init(seq as *mut _, size) }
  }
  fn sequence_fini(seq: &mut rosidl_runtime_rs::Sequence<Self>) {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Takeoff_Response__Sequence__fini(seq as *mut _) }
  }
  fn sequence_copy(in_seq: &rosidl_runtime_rs::Sequence<Self>, out_seq: &mut rosidl_runtime_rs::Sequence<Self>) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Takeoff_Response__Sequence__copy(in_seq, out_seq as *mut _) }
  }
}

impl rosidl_runtime_rs::Message for Takeoff_Response {
  type RmwMsg = Self;
  fn into_rmw_message(msg_cow: std::borrow::Cow<'_, Self>) -> std::borrow::Cow<'_, Self::RmwMsg> { msg_cow }
  fn from_rmw_message(msg: Self::RmwMsg) -> Self { msg }
}

impl rosidl_runtime_rs::RmwMessage for Takeoff_Response where Self: Sized {
  const TYPE_NAME: &'static str = "uav_nav_interfaces/srv/Takeoff_Response";
  fn get_type_support() -> *const std::ffi::c_void {
    // SAFETY: No preconditions for this function.
    unsafe { rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__Takeoff_Response() }
  }
}


#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__Land_Request() -> *const std::ffi::c_void;
}

#[link(name = "uav_nav_interfaces__rosidl_generator_c")]
extern "C" {
    fn uav_nav_interfaces__srv__Land_Request__init(msg: *mut Land_Request) -> bool;
    fn uav_nav_interfaces__srv__Land_Request__Sequence__init(seq: *mut rosidl_runtime_rs::Sequence<Land_Request>, size: usize) -> bool;
    fn uav_nav_interfaces__srv__Land_Request__Sequence__fini(seq: *mut rosidl_runtime_rs::Sequence<Land_Request>);
    fn uav_nav_interfaces__srv__Land_Request__Sequence__copy(in_seq: &rosidl_runtime_rs::Sequence<Land_Request>, out_seq: *mut rosidl_runtime_rs::Sequence<Land_Request>) -> bool;
}

// Corresponds to uav_nav_interfaces__srv__Land_Request
#[cfg_attr(feature = "serde", derive(Deserialize, Serialize))]


// This struct is not documented.
#[allow(missing_docs)]

#[allow(non_camel_case_types)]
#[repr(C)]
#[derive(Clone, Debug, PartialEq, PartialOrd)]
pub struct Land_Request {

    // This member is not documented.
    #[allow(missing_docs)]
    pub height: f32,


    // This member is not documented.
    #[allow(missing_docs)]
    pub duration: f32,

}



impl Default for Land_Request {
  fn default() -> Self {
    unsafe {
      let mut msg = std::mem::zeroed();
      if !uav_nav_interfaces__srv__Land_Request__init(&mut msg as *mut _) {
        panic!("Call to uav_nav_interfaces__srv__Land_Request__init() failed");
      }
      msg
    }
  }
}

impl rosidl_runtime_rs::SequenceAlloc for Land_Request {
  fn sequence_init(seq: &mut rosidl_runtime_rs::Sequence<Self>, size: usize) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Land_Request__Sequence__init(seq as *mut _, size) }
  }
  fn sequence_fini(seq: &mut rosidl_runtime_rs::Sequence<Self>) {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Land_Request__Sequence__fini(seq as *mut _) }
  }
  fn sequence_copy(in_seq: &rosidl_runtime_rs::Sequence<Self>, out_seq: &mut rosidl_runtime_rs::Sequence<Self>) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Land_Request__Sequence__copy(in_seq, out_seq as *mut _) }
  }
}

impl rosidl_runtime_rs::Message for Land_Request {
  type RmwMsg = Self;
  fn into_rmw_message(msg_cow: std::borrow::Cow<'_, Self>) -> std::borrow::Cow<'_, Self::RmwMsg> { msg_cow }
  fn from_rmw_message(msg: Self::RmwMsg) -> Self { msg }
}

impl rosidl_runtime_rs::RmwMessage for Land_Request where Self: Sized {
  const TYPE_NAME: &'static str = "uav_nav_interfaces/srv/Land_Request";
  fn get_type_support() -> *const std::ffi::c_void {
    // SAFETY: No preconditions for this function.
    unsafe { rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__Land_Request() }
  }
}


#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__Land_Response() -> *const std::ffi::c_void;
}

#[link(name = "uav_nav_interfaces__rosidl_generator_c")]
extern "C" {
    fn uav_nav_interfaces__srv__Land_Response__init(msg: *mut Land_Response) -> bool;
    fn uav_nav_interfaces__srv__Land_Response__Sequence__init(seq: *mut rosidl_runtime_rs::Sequence<Land_Response>, size: usize) -> bool;
    fn uav_nav_interfaces__srv__Land_Response__Sequence__fini(seq: *mut rosidl_runtime_rs::Sequence<Land_Response>);
    fn uav_nav_interfaces__srv__Land_Response__Sequence__copy(in_seq: &rosidl_runtime_rs::Sequence<Land_Response>, out_seq: *mut rosidl_runtime_rs::Sequence<Land_Response>) -> bool;
}

// Corresponds to uav_nav_interfaces__srv__Land_Response
#[cfg_attr(feature = "serde", derive(Deserialize, Serialize))]


// This struct is not documented.
#[allow(missing_docs)]

#[allow(non_camel_case_types)]
#[repr(C)]
#[derive(Clone, Debug, PartialEq, PartialOrd)]
pub struct Land_Response {

    // This member is not documented.
    #[allow(missing_docs)]
    pub success: bool,


    // This member is not documented.
    #[allow(missing_docs)]
    pub message: rosidl_runtime_rs::String,

}



impl Default for Land_Response {
  fn default() -> Self {
    unsafe {
      let mut msg = std::mem::zeroed();
      if !uav_nav_interfaces__srv__Land_Response__init(&mut msg as *mut _) {
        panic!("Call to uav_nav_interfaces__srv__Land_Response__init() failed");
      }
      msg
    }
  }
}

impl rosidl_runtime_rs::SequenceAlloc for Land_Response {
  fn sequence_init(seq: &mut rosidl_runtime_rs::Sequence<Self>, size: usize) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Land_Response__Sequence__init(seq as *mut _, size) }
  }
  fn sequence_fini(seq: &mut rosidl_runtime_rs::Sequence<Self>) {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Land_Response__Sequence__fini(seq as *mut _) }
  }
  fn sequence_copy(in_seq: &rosidl_runtime_rs::Sequence<Self>, out_seq: &mut rosidl_runtime_rs::Sequence<Self>) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__Land_Response__Sequence__copy(in_seq, out_seq as *mut _) }
  }
}

impl rosidl_runtime_rs::Message for Land_Response {
  type RmwMsg = Self;
  fn into_rmw_message(msg_cow: std::borrow::Cow<'_, Self>) -> std::borrow::Cow<'_, Self::RmwMsg> { msg_cow }
  fn from_rmw_message(msg: Self::RmwMsg) -> Self { msg }
}

impl rosidl_runtime_rs::RmwMessage for Land_Response where Self: Sized {
  const TYPE_NAME: &'static str = "uav_nav_interfaces/srv/Land_Response";
  fn get_type_support() -> *const std::ffi::c_void {
    // SAFETY: No preconditions for this function.
    unsafe { rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__Land_Response() }
  }
}


#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__GoTo_Request() -> *const std::ffi::c_void;
}

#[link(name = "uav_nav_interfaces__rosidl_generator_c")]
extern "C" {
    fn uav_nav_interfaces__srv__GoTo_Request__init(msg: *mut GoTo_Request) -> bool;
    fn uav_nav_interfaces__srv__GoTo_Request__Sequence__init(seq: *mut rosidl_runtime_rs::Sequence<GoTo_Request>, size: usize) -> bool;
    fn uav_nav_interfaces__srv__GoTo_Request__Sequence__fini(seq: *mut rosidl_runtime_rs::Sequence<GoTo_Request>);
    fn uav_nav_interfaces__srv__GoTo_Request__Sequence__copy(in_seq: &rosidl_runtime_rs::Sequence<GoTo_Request>, out_seq: *mut rosidl_runtime_rs::Sequence<GoTo_Request>) -> bool;
}

// Corresponds to uav_nav_interfaces__srv__GoTo_Request
#[cfg_attr(feature = "serde", derive(Deserialize, Serialize))]


// This struct is not documented.
#[allow(missing_docs)]

#[allow(non_camel_case_types)]
#[repr(C)]
#[derive(Clone, Debug, PartialEq, PartialOrd)]
pub struct GoTo_Request {

    // This member is not documented.
    #[allow(missing_docs)]
    pub goal: geometry_msgs::msg::rmw::Point,


    // This member is not documented.
    #[allow(missing_docs)]
    pub duration: f32,

}



impl Default for GoTo_Request {
  fn default() -> Self {
    unsafe {
      let mut msg = std::mem::zeroed();
      if !uav_nav_interfaces__srv__GoTo_Request__init(&mut msg as *mut _) {
        panic!("Call to uav_nav_interfaces__srv__GoTo_Request__init() failed");
      }
      msg
    }
  }
}

impl rosidl_runtime_rs::SequenceAlloc for GoTo_Request {
  fn sequence_init(seq: &mut rosidl_runtime_rs::Sequence<Self>, size: usize) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__GoTo_Request__Sequence__init(seq as *mut _, size) }
  }
  fn sequence_fini(seq: &mut rosidl_runtime_rs::Sequence<Self>) {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__GoTo_Request__Sequence__fini(seq as *mut _) }
  }
  fn sequence_copy(in_seq: &rosidl_runtime_rs::Sequence<Self>, out_seq: &mut rosidl_runtime_rs::Sequence<Self>) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__GoTo_Request__Sequence__copy(in_seq, out_seq as *mut _) }
  }
}

impl rosidl_runtime_rs::Message for GoTo_Request {
  type RmwMsg = Self;
  fn into_rmw_message(msg_cow: std::borrow::Cow<'_, Self>) -> std::borrow::Cow<'_, Self::RmwMsg> { msg_cow }
  fn from_rmw_message(msg: Self::RmwMsg) -> Self { msg }
}

impl rosidl_runtime_rs::RmwMessage for GoTo_Request where Self: Sized {
  const TYPE_NAME: &'static str = "uav_nav_interfaces/srv/GoTo_Request";
  fn get_type_support() -> *const std::ffi::c_void {
    // SAFETY: No preconditions for this function.
    unsafe { rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__GoTo_Request() }
  }
}


#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__GoTo_Response() -> *const std::ffi::c_void;
}

#[link(name = "uav_nav_interfaces__rosidl_generator_c")]
extern "C" {
    fn uav_nav_interfaces__srv__GoTo_Response__init(msg: *mut GoTo_Response) -> bool;
    fn uav_nav_interfaces__srv__GoTo_Response__Sequence__init(seq: *mut rosidl_runtime_rs::Sequence<GoTo_Response>, size: usize) -> bool;
    fn uav_nav_interfaces__srv__GoTo_Response__Sequence__fini(seq: *mut rosidl_runtime_rs::Sequence<GoTo_Response>);
    fn uav_nav_interfaces__srv__GoTo_Response__Sequence__copy(in_seq: &rosidl_runtime_rs::Sequence<GoTo_Response>, out_seq: *mut rosidl_runtime_rs::Sequence<GoTo_Response>) -> bool;
}

// Corresponds to uav_nav_interfaces__srv__GoTo_Response
#[cfg_attr(feature = "serde", derive(Deserialize, Serialize))]


// This struct is not documented.
#[allow(missing_docs)]

#[allow(non_camel_case_types)]
#[repr(C)]
#[derive(Clone, Debug, PartialEq, PartialOrd)]
pub struct GoTo_Response {

    // This member is not documented.
    #[allow(missing_docs)]
    pub success: bool,


    // This member is not documented.
    #[allow(missing_docs)]
    pub message: rosidl_runtime_rs::String,

}



impl Default for GoTo_Response {
  fn default() -> Self {
    unsafe {
      let mut msg = std::mem::zeroed();
      if !uav_nav_interfaces__srv__GoTo_Response__init(&mut msg as *mut _) {
        panic!("Call to uav_nav_interfaces__srv__GoTo_Response__init() failed");
      }
      msg
    }
  }
}

impl rosidl_runtime_rs::SequenceAlloc for GoTo_Response {
  fn sequence_init(seq: &mut rosidl_runtime_rs::Sequence<Self>, size: usize) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__GoTo_Response__Sequence__init(seq as *mut _, size) }
  }
  fn sequence_fini(seq: &mut rosidl_runtime_rs::Sequence<Self>) {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__GoTo_Response__Sequence__fini(seq as *mut _) }
  }
  fn sequence_copy(in_seq: &rosidl_runtime_rs::Sequence<Self>, out_seq: &mut rosidl_runtime_rs::Sequence<Self>) -> bool {
    // SAFETY: This is safe since the pointer is guaranteed to be valid/initialized.
    unsafe { uav_nav_interfaces__srv__GoTo_Response__Sequence__copy(in_seq, out_seq as *mut _) }
  }
}

impl rosidl_runtime_rs::Message for GoTo_Response {
  type RmwMsg = Self;
  fn into_rmw_message(msg_cow: std::borrow::Cow<'_, Self>) -> std::borrow::Cow<'_, Self::RmwMsg> { msg_cow }
  fn from_rmw_message(msg: Self::RmwMsg) -> Self { msg }
}

impl rosidl_runtime_rs::RmwMessage for GoTo_Response where Self: Sized {
  const TYPE_NAME: &'static str = "uav_nav_interfaces/srv/GoTo_Response";
  fn get_type_support() -> *const std::ffi::c_void {
    // SAFETY: No preconditions for this function.
    unsafe { rosidl_typesupport_c__get_message_type_support_handle__uav_nav_interfaces__srv__GoTo_Response() }
  }
}






#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_service_type_support_handle__uav_nav_interfaces__srv__Takeoff() -> *const std::ffi::c_void;
}

// Corresponds to uav_nav_interfaces__srv__Takeoff
#[allow(missing_docs, non_camel_case_types)]
pub struct Takeoff;

impl rosidl_runtime_rs::Service for Takeoff {
    type Request = Takeoff_Request;
    type Response = Takeoff_Response;

    fn get_type_support() -> *const std::ffi::c_void {
        // SAFETY: No preconditions for this function.
        unsafe { rosidl_typesupport_c__get_service_type_support_handle__uav_nav_interfaces__srv__Takeoff() }
    }
}




#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_service_type_support_handle__uav_nav_interfaces__srv__Land() -> *const std::ffi::c_void;
}

// Corresponds to uav_nav_interfaces__srv__Land
#[allow(missing_docs, non_camel_case_types)]
pub struct Land;

impl rosidl_runtime_rs::Service for Land {
    type Request = Land_Request;
    type Response = Land_Response;

    fn get_type_support() -> *const std::ffi::c_void {
        // SAFETY: No preconditions for this function.
        unsafe { rosidl_typesupport_c__get_service_type_support_handle__uav_nav_interfaces__srv__Land() }
    }
}




#[link(name = "uav_nav_interfaces__rosidl_typesupport_c")]
extern "C" {
    fn rosidl_typesupport_c__get_service_type_support_handle__uav_nav_interfaces__srv__GoTo() -> *const std::ffi::c_void;
}

// Corresponds to uav_nav_interfaces__srv__GoTo
#[allow(missing_docs, non_camel_case_types)]
pub struct GoTo;

impl rosidl_runtime_rs::Service for GoTo {
    type Request = GoTo_Request;
    type Response = GoTo_Response;

    fn get_type_support() -> *const std::ffi::c_void {
        // SAFETY: No preconditions for this function.
        unsafe { rosidl_typesupport_c__get_service_type_support_handle__uav_nav_interfaces__srv__GoTo() }
    }
}


