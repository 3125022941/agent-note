#include <iostream>
using namespace std;
#include<string>
template<class T1,class T2>
class Person{
public:
    Person(T1 name,T2 age){
        this->m_Name=name;
        this->m_Age=age;
    }
    void showPerson(){
        cout<<"name:"<<this->m_Name<<"age:"<<this->m_Age<<endl;
    }
    T1 m_Name;
    T2 m_Age;
};
//1.指定传入类型 实际开发最常用
void printPerson1(Person<string,int>& p1){
    p1.showPerson();
}
void test01(){
    Person<string,int>p1("孙悟空",18);
    p1.showPerson();
}
//2.参数模板化
template<class T1,class T2>
void printPerson2(Person<T1,T2>& p1){
    p1.showPerson();
    cout<<"T1的类型为:"<<typeid(T1).name()<<endl;
    cout<<"T2的类型为:"<<typeid(T2).name()<<endl;
}
void test02(){
    Person<string,int>p1("孙悟空1",18);
    printPerson2(p1);
}
//3.整个类模板化
template<class T>
void printPerson3(T &p){
    p.showPerson();
    cout<<"T的类型为:"<<typeid(T).name()<<endl;
    
}
void test03(){
    Person<string,int>p1("唐僧",128);
    printPerson3(p1);
}
int main(){
    test01();
    //test02();
    //test03();
    return 0;
}