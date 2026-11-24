#pragma once 

enum class DriveState{
    Stopped,
    Moving
};

enum class StopReason{
Startup, // whenn power is on
ExplicitStop, // when command is send to stop the robot
CommandExpired,// command timeout
HeartbeatLost,// no heartBeat for too long 
Hazard // seeing a wall  something that stops the robot and its a sign that all of the commands comming will not be executed and will not work

/* 
One more important rule: while the hazard is on,
 a new move command must not make the wheels move.
 The hazard comes first, and commands never override i
*/
};

/* 
example use of enum class
    Color c = Color::Red;

    // 1. Type-safe comparisons
    if (c == Color::Red) {
        std::cout << "It is red.\n";
    }
*/