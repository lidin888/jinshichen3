using Cxx = import "./include/c++.capnp";
$Cxx.namespace("cereal");

@0xb526ba661d550a59;

# custom.capnp: a home for empty structs reserved for custom forks
# These structs are guaranteed to remain reserved and empty in mainline
# cereal, so use these if you want custom events in your fork.

# DO rename the structs
# DON'T change the identifier (e.g. @0x81c2f05a394cf4af)

struct CustomReserved0 @0x81c2f05a394cf4af {
}

struct CustomReserved1 @0xaedffd8f31e7b55d {
}

struct CustomReserved2 @0xf35cc4560bbf6ec2 {
}

struct CustomReserved3 @0xda96579883444c35 {
}

struct CustomReserved4 @0x80ae746ee2596b11 {
}

struct CustomReserved5 @0xa5cd762cd951a455 {
}

struct CustomReserved6 @0xf98d843bfd7004a3 {
}

struct CustomReserved7 @0xb86e6369214c01c8 {
}

struct CustomReserved8 @0xf416ec09499d9d19 {
}

struct CustomReserved9 @0xa1680744031fdb2d {
}

struct CustomReserved10 @0xcb9fd56c7057593a {
}

struct CustomReserved11 @0xc2243c65e0340384 {
}

struct CustomReserved12 @0x9ccdc8676701b412 {
}

struct CustomReserved13 @0xcd96dafb67a082d0 {
}

struct CustomReserved14 @0xb057204d7deadf3f {
}

struct CustomReserved15 @0xbd443b539493bc68 {
}

struct CustomReserved16 @0xfc6241ed8877b611 {
}

struct CustomReserved17 @0xa30662f84033036c {
}

struct CustomReserved18 @0xc86a3d38d13eb3ef {
}

struct CustomReserved19 @0xa4f1eb3323f5f582 {
}

struct CustomReserved20 @0xc2a02119233e1401 {
}

struct CustomReserved21 @0xe38e79424813810e {
}

struct CustomReserved22 @0xe8abea208e3b3c83 {
}

struct CustomReserved23 @0xa07b86cd29305f80 {
}

struct CustomReserved24 @0xb294c1f241d8a381 {
}

struct CustomReserved25 @0x8993f1cfc965e009 {
}

struct CustomReserved26 @0x8fd53b43d0d6b142 {
}

struct CustomReserved27 @0xfc6ae9ac5f35ea88 {
}

struct CustomReserved28 @0xd1f0af79732f457e {
}

struct CustomReserved29 @0x80a197e6cb5021d8 {
}

struct CustomReserved30 @0xb110678933aa60ba {
}

struct CustomReserved31 @0xb0380b09ce9cbd16 {
}

struct CustomReserved32 @0xf8425ce1c7057bdf {
}

struct CustomReserved33 @0xd318688957d0a39c {
}

struct CustomReserved34 @0xdbdc136841a3728d {
}

struct CustomReserved35 @0xfb8c06f200ba466d {
}

struct CustomReserved36 @0xceeb3687328f0489 {
}

struct CustomReserved37 @0xf5a083d82a4b02eb {
}

struct CustomReserved38 @0xfe80891f3ac13743 {
}

struct CustomReserved39 @0x85586582f6ddb555 {
}

# EOP10 fork-specific structs
struct EopControlsState @0xa4b8f242816cbfcc {
}

struct ModelExt @0xd1d06c516b291666 {
}

struct LoopdState @0xbedce50b44bd7982 {
}

struct RecordersHealth @0xd8d93e2e2b58e0cb {
}
