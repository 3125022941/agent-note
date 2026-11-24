#include <iostream>
using namespace std;
#include <string>
#include <vector>

class Person{
public:
    Person(string name,int age){
        this->m_Name=name;
        this->m_Age=age;
    }
    string m_Name;
    int m_Age;
};
void test01(){
    //创建了一个vector容器，数组
    vector<Person>v;
    Person p1("aaa",10);
    Person p2("bbb",11);
    Person p3("ccc",12);

    v.push_back(p1);
    v.push_back(p2);
    v.push_back(p3);

    for(vector<Person>::iterator it=v.begin();it!=v.end();it++){
        cout<<"姓名:"<<(*it).m_Name<<endl;
        cout<<"年龄:"<<it->m_Age<<endl;
        
    }

}
//存放自定义数据类型 指针
void test02(){
    vector<Person*>v;
  
    Person p1("aaa",10);
    Person p2("bbb",11);
    Person p3("ccc",12);

    v.push_back(&p1);
    v.push_back(&p2);
    v.push_back(&p3);
    for(vector<Person*>::iterator it=v.begin();it!=v.end();it++){
        cout<<"姓名:"<<(*it)->m_Name<<endl;
        cout<<"年龄:"<<(*it)->m_Age<<endl;
    }
}
int main(){
    //test01();
    test02();
    return 0;
}