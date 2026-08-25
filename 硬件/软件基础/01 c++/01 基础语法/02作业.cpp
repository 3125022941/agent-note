#include <iostream>
using namespace std;

//把值限制在0~255
double clamp(double v){
    if(v<0)return 0;
    if(v>255)return 255;
    return v;
}
//YUV->RGB
void yuv2rgb(double y,double u,double v,double& r,double& g,double& b){
    ;
}
}