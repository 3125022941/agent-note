#include <iostream>
using namespace std;

//把值限制在0~255
double clamp(double v){
    if(v<0)return 0;
    if(v>255)return 255;
    return v;
}
//YUV->RGB
void yuv2rgb(double Y,double U,double V,int& r,int& g,int& b){
    double R=Y+1.13983*(V-128);
    double G=Y-0.39465*(U- 128) - 0.58060 * (V - 128);
    double B = Y + 2.03211 * (U - 128);
    r = (int)clamp(R);
    g = (int)clamp(G);
    b = (int)clamp(B);
}
// RGB -> YUV
void rgb2yuv(int r, int g, int b, double& Y, double& U, double& V) {
    Y = 0.299 * r + 0.587 * g + 0.114 * b;
    U = -0.14713 * r - 0.28886 * g + 0.436 * b + 128;
    V = 0.615 * r - 0.51498 * g - 0.10001 * b + 128;
}
int main
}