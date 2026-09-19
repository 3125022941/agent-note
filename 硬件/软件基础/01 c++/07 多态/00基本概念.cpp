#include <iostream>
using namespace std;
//动态多态满足条件
//1.继承关系
//2.子类要重写父类的虚函数

//动态多态使用
//父类的指针或者引用 执行子类对象
class Animal{
public:
    //虚函数
    virtual void speak(){
        cout<<"动物在说话"<<endl;
    }
};
class Cat :public Animal{
public:
    //重写父类的虚函数
    //重写 函数返回值类型 函数名 参数列表 完全一致
    virtual void speak(){
        cout<<"猫在说话"<<endl;
    }
};
//执行说话的函数
//地址早绑定 在编译阶段确定了函数地址
//如果想执行让猫说话 需要运行阶段绑定 ，地址晚绑定
void doSpeak(Animal& a){ //父类的引用或者指针指向传入的对象 Animal  &animal=cat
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