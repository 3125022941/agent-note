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
int main(){
    Npc npc1;
    npc1.name_="class npc1";
    
    Npc npc2;
    npc2.name_="class npc2";
    npc1.Attack(10);
    npc2.Attack(10);
}