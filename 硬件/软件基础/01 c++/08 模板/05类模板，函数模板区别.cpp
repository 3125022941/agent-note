#include <iostream>
using namespace std;
#include<string>

template<class NameType,class AgeType>
class Person{
public:
    Person(NameType name,AgeType age){
        this->m_Name=name;
        this->m_Age=age;    
    }
    void showPerson(){
        cout<<"name:"<<this->m_Name<<"age:"<<this->m_Age<<endl;
    }
    NameType m_Name;
    AgeType m_Age;

};
//1.类模板没有自动类型推导使用方式
void test01(){
    //Person p("孙悟空",18); 错误
    Person<string,int>p1("孙悟空",18);
    p1.showPerson();
    
}
int main(){
    test01();
    return 0;
}