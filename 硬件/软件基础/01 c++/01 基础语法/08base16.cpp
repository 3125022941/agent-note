#include <iostream>
#include <string>
#include <vector>
using namespace std;
//编码用的映射表
const string base16_enc_tab="0123456789ABCDEF";
int main(){
    string teststr="测试用于base16的字符串";
    
    //base16编码
    string base16str;
    //unsigned char和char的区别
    //8位一个字节
    //unsigned char 无符号字符在做算术运算不管符号
    //char第一位是符号位 二进制不能有正负号
    for(unsigned char c:teststr){
        char h=c>>4; //移位丢弃低位0100 0001>>4 0000 0100
        char l=c&0b00001111; //c++14 c&0x0f 0100 0001=>0000
        base16str+=base16_enc_tab[h];
        base16str+=base16_enc_tab[l];//0~5=>'0'~'9' 'A'~'F'
    }
    cout<<base16str<<endl;
    
    //base16解码
    string ostr;
    for(int i=0;i<base16str.size();i+=2){
        char ch=base16str[i];
        char cl=base16str[i+1];
        //'A'=>
    }

}