

#pragma once 
// to read the file only once 

class DriveOutput{

    public:
     virtual ~DriveOutput()= default; //() dont  forget
     // virtual means it can be overrided by any other 

     virtual void setSpeeds(double linear_mps, double angular_rps) =0; // = 0 means it doesnt do any thing the function as it is virtual can be overrided
     // linearMovement  meter per second , radian per second 
};

/* 
What you're building: the safety checker that sits before the motor. A fake motor stands in for the real one, so everything can be tested on your laptop. Later, someone replaces the fake motor with a real one, and your checking logic stays the same.

Your checks, as you said:

The seq check, which ignores old or repeated commands.
The movement values (linear_mps and angular_rps). Your code keeps them inside the limits (±0.25 and ±0.8), and it clamps them even if a command asks for more.

The controller that applies all the safety rules. applies its safeties before making any real move ,it test  the things and see the saftey option to make

*/
// comments must be down as if it is above the pragma is may crach the file 