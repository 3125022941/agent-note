#include <iostream>
using namespace std;
//参数默认值 从右边开始
void TestFuncDec(int x,int y=200,int z=300){
        cout<<"TestFuncDec:"<<x<<","<<y<<","<<z<<endl;

}



void Test(int p){
    cout<<"Test:"<<p<<endl;
}
//重载函数 函数同名   参数不同类型或者数量的参数
void TestOverload(int x){
    cout<<"int:"<<x<<endl;
    Test(x);
}
void TestOverload(float x){
    cout<<"float:"<<x<<endl;
    if(x-(int)x>0.5)
        x++;
    Test(x);
}

void TestOverload(double x,double y){
    cout<<"double:"<<x<<","<<y<<endl;
    Test(x+y);
}
int main(){
    TestFuncDec(100);
    TestFuncDec(101,102);
    TestFuncDec(201,202,203);
    TestOverload(100);
    TestOverload(1.3f);   
    TestOverload(1.7,1.8);
}