#include <iostream>
using namespace std;
#include <string>
//1.比较
void test01(){
    string s1="xello";
    string s2="hello";
    if(s1.compare(s2)==0){
        cout<<"相等"<<endl;
    }else if(s1.compare(s2)>0){
        cout<<"s1大于s2"<<endl;
    }else{
        cout<<"s1小于s2"<<endl;
    }
}
//2.
int main(){
    test01();
    return 0;
}