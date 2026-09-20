#include <iostream>
using namespace std;
#include<string>
//有些特定数据类型，需要用具体化方式做特殊实现
class Person{
public:
    Person(string name,int age){
        this->m_Name=name;
        this->m_Age=age;
    }
    string m_Name;
    int m_Age;

};
//对比两个数据是否相等函数，报错
template<class T>
bool myCompare(T a,T b){
    if(a==b){   
        return true;
    }
    return false;
}
//利用具体化Person的版本实现代码，具体化优先调用
template<>bool myCompare(Person p1,Person p2){
    if(p1.m_Name==p2.m_Name && p1.m_Age==p2.m_Age)
     {
        return true;
     }else{
        return false;
     }
}
void test01(){
    int a=10;
    int b=10;
    bool ret=myCompare(a,b);
    if(ret){
        cout<<"a和b相等"<<endl;
    }else{
        cout<<"a和b不相等"<<endl;
    }
}
void test02(){
    Person p1("Tom",10);
    Person p2("Tom",10);
    bool ret=myCompare(p1,p2);
    if(ret){
        cout<<"p1和p2相等"<<endl;
    }else{
        cout<<"p1和p2不相等"<<endl;
    }
}
int main(){
    test01();
    test02();
    return 0;
}