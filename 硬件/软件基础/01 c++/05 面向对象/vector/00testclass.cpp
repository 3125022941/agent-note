#include <iostream>
#include <string>
#include <vector>
using namespace std;
//三个npc 
class Npc{
    pulic:
    string name_;
    int health_=100;
    void Attack(int atk){
        health_=health_-atk;
        cout<<name_<<"被攻击了"<<endl<<"-"<<atk<<endl;
    }

}
int main(){

}