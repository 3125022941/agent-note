#include <iostream>
#include <string>
#include <vector>
using namespace std;
//三个npc 
class Npc{
    public:
    string name_;
    int health_=100;
    void Attack(int atk){
        health_=health_-atk;
        cout<<name_<<"被攻击了"<<endl<<"-"<<atk<<endl;
    }

};
//类型名称 首字母大写 每个单词首字母大写
//
class MyClass{
    public:
    //成员变量
    int x{0}; 
    int y{0};
    chat name[16]{"myclass name"};
};


int main(){
    Npc npc1;
    npc1.name_="class npc1";
    
    Npc npc2;
    npc2.name_="class npc2";
    npc1.Attack(10);
    npc2.Attack(10);

    MyClass mc1;
    cout<<sizeof(mc1)<<"|"<<sizeof(MyClass)<<endl;
}