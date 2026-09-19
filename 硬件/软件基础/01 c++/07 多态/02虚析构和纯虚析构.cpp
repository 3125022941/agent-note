#include <iostream>
#include <string>
using namespace std;
class Animal{
public:
    Animal(){
        cout<<"animal构造"<<endl;
    }
    //纯虚函数 
    virtual void speak()=0;
    
    //没加虚析构，
    // virtual ~Animal(){ //虚析构函数 父类指针释放子类对象时不干净的问题
    //     cout<<"animal析构"<<endl;
    // }
    
    //有了纯虚析构之后，这个类也属于抽象类，无法示例化对象
    virtual ~Animal()=0; //纯虚析构 需要声明 需要实现
};
//必须类内声明类外实现：静态成员变量+纯虚析构
Animal::~Animal(){
    cout<<"Animalchun析构函数调用"<<endl;
}

class Cat:public Animal{
public:
    Cat(string name){
        cout<<"cat构造"<<endl;
        m_Name = new string(name);
    }
    virtual void speak(){
        cout<<*m_Name<<"小猫在说话"<<endl;
    }
     ~Cat(){ 
        if(m_Name!=NULL){
            cout<<"cat析构"<<endl;
            delete m_Name; //
            m_Name = NULL;
        }
    }
    string *m_Name;
};
void test01(){
    Animal *animal=new Cat("小白");
    animal->speak();
    //父类指针在析构的时候 不会调用子类中析构函数
    //导致子类如果有堆区属性，出现内存泄露
    delete animal; //没加析构编译器早绑定写死Animal::`~Animal
    //virtual 就变成运行时查表
}
int main(){
    test01();
    return 0;
}