obj-m += ghost_grant.o
CFLAGS_REMOVE_ghost_grant.o := $(CC_FLAGS_FTRACE) -fstack-protector-strong
CFLAGS_ghost_grant.o := -fno-stack-protector -fno-sanitize=all -fno-asynchronous-unwind-tables
