# pragma once

struct DriveConfig
{
   double max_linear_mps = 0.25;

   double max_angular_rps =0.8;
   int heartbeat_timeout_ms=1000;//PC is alive and still connected.the time it gets the instruction it meeans when it is alive
};




// header plus plus  hpp we use it as is stores the declaration , share code to cpp 

// rules fr moving 