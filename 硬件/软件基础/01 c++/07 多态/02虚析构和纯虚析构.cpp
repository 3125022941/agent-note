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
    ~Animal(){
        cout<<"animal析构"<<endl;
    }

};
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
            delete m_Name;
            m_Name = NULL;
        }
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