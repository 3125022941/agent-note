#include <iostream>
#include <string>
using namespace std;
class Animal{
public:
    //纯虚函数
    virtual void speak()=0;


};
class Cat:public Animal{
public:
    Cat(string name){
        m_Name = new string(name);
    }
    virtual void speak(){
        cout<<*m_Name<<"小猫在说话"<<endl;
    }
    string *m_Name;
};
void test01(){
    Animal *animal=new Cat("小白");
    animal->speak();
    delete animal;
}
int main(){
    test01();
    return 0;
}