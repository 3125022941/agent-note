#include <iostream>
using namespace std;
class MyClass{
    public:
    //构造函数
    MyClass(){
        cout<<"create MyClass"<<endl; 
    }
};
//MyClass::MyClass(){}
int main(){
    MyClass mc; //创建对象的时候调用
    
}
