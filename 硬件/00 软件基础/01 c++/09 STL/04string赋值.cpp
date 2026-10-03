#include <iostream>
using namespace std;
#include <string>
void test01(){
    string s1;
    s1="hello";
    cout<<"s1:"<<s1<<endl;
    
    string s2;
    s2=s1;
    cout<<"s2:"<<s2<<endl;

    string s4;
    s4.assign("hi");
    cout<<"s4:"<<s4<<endl;

    string s5;
    s5.assign("helli my friend",5);
    cout<<"s5:"<<s5<<endl;

    string s6;
    s6.assign(s5);
    cout<<"s6:"<<s6<<endl;

    string s7;
    s7.assign(10,'w');
    cout<<"s7:"<<s7<<endl;
}
int main(){
    test01();
    return 0;
}