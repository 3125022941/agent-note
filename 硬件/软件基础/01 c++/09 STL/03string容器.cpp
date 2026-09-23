#include <iostream>
using namespace std;
#include <string>
//string 构造函数
/*
 * string(); //默认构造函数
 * string(const char* str); //使用字符串str初始化
 * string(const string& str); //拷贝构造函数
 * string(int n,const char& ch); //重复构造函数
 * */
void test01(){
    string s1;
    
    const char* str="hello";
    string s2(str);
    cout<<"s2:"<<s2<<endl;

    string s3(s2);
    cout<<"s3:"<<s3<<endl;
    
    string s4(10,'a');
    cout<<"s4:"<<s4<<endl;
}
int main(){
    test01();
    return 0;
}