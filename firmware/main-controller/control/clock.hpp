#pragma once 

#include <cstdint>
using namespace std;
class Clock { // gives me the time
    public:
    
    virtual ~Clock()=default;

    virtual int64_t nowMs() const =0; // the miliseconds right now
};

class FakeClock :public Clock {
private: int64_t now_ms_=0;
public:
int64_t nowMs() const override {return now_ms_;}
 void advance(int64_t ms){now_ms_+=ms;}

};
