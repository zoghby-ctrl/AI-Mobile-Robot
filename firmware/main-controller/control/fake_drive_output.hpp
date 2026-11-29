#pragma once 

#include <vector>
# include "drive_output.hpp"
 using namespace std; 

 struct SpeedRecord
 {
    double linear_mps;
    double angular_rps;
 };

 class  FakeDriveOutput : public DriveOutput{
    public:
 void setSpeeds(double linear_mps, double angular_rps) override {
    history.push_back({linear_mps,angular_rps});} // pushBack means to make them at the end of the list as when orders come it will come sequntially 
    /* 
line 1: (0.2, 0.0)   <- told to move (first)
line 2: (0.1, 0.5)   <- told to turn (later)
line 3: (0.0, 0.0)   <- told to stop (newest)
    */
bool isStopped() const{ // const is just to get information and change nothing form the funtion
if (history.empty()) return true;
return history.back().linear_mps==0.0 && history.back().angular_rps==0.0;
// check the newest input if it is equal to 00 no motion or turning
}


 vector<SpeedRecord> history; // vector name is history and the describe of what it have is speed record

 };


 