#include <iostream>
using namespace std;
#include <string>
void test01(){
    string s1="我";
    s1+="爱cpp";
    cout<<"s1:"<<s1<<endl;

    string s2="11python";
    s1+=s2;
    cout<<"s1:"<<s1<<endl;

    string s3 ="I";
    s3.append("love");
    cout<<"s3:"<<s3<<endl;
    s3.append("cppdddd",4);
    cout<<"s3:"<<s3<<endl;

    s3.append(s2,0,3); //从s2的第0个字符开始，拼接3个字符,汉字占两个字节
    cout<<"1s3:"<<s3<<endl;
}
int main(){
    test01();
    return 0;
}