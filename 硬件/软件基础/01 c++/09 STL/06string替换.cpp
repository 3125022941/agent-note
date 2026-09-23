#include <iostream>
using namespace std;
#include <string>

//1.查找
void test01(){
    string s1="abcdefg";
    int pos=s1.find("de");
    if(pos==-1){
        cout<<"未找到"<<endl;
    }else{
        cout<<"pos:"<<pos<<endl;
    }
    //rfind 从后往前查找，返回的是最后一个字符的索引
    pos=s1.rfind("de");
    if(pos==-1){
        cout<<"未找到"<<endl;
    }else{
        cout<<"pos:"<<pos<<endl;
    }
}
//2.替换
void test02(){
    string s1="abcdefg";
    int pos=s1.find("de");
    if(pos!=-1){
        s1.replace(pos,2,"DE");
        cout<<"s1:"<<s1<<endl;
    }
}
//3.删除
void test03(){
    string s1="abcdefg";
    int pos=s1.find("de");
    if(pos!=-1){
        s1.erase(pos,2);
        cout<<"s1:"<<s1<<endl;
    }
}
int main(){
    test01();
    test02();
    test03();
    return 0;
}