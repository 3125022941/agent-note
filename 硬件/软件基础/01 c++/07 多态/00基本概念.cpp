#include <iostream>
using namespace std;

class Animal{
public:
    //虚函数
    virtual void speak(){
        cout<<"动物在说话"<<endl;
    }
};
class Cat :public Animal{
public:
    void speak(){
        cout<<"猫在说话"<<endl;
    }
};
//执行说话的函数
//地址早绑定 在编译阶段确定了函数地址
//如果想执行让猫说话 需要运行阶段绑定 ，地址晚绑定
void doSpeak(Animal& a){
    a.speak();
}
void test01(){
    Cat cat;
    doSpeak(cat);
}
int main(){
    test01();
    return 0;
}