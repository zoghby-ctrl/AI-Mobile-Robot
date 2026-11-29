#pragma once

#include <cstdint>

using namespace std;

enum class CommandType {
    Move,
    Turn,
    Stop
};
 // package one line holding everything in one command 
struct Command {
    CommandType type; // tells you the type of wha tyou got  as move 
    int64_t seq;// sequence like who came first
    int64_t ttl_remaining_ms;// the command is valid for how many seconds 
    double linear_mps; // the speed for going forward 
    double angular_rps;// the speed for turning كام الأنهناء 
};