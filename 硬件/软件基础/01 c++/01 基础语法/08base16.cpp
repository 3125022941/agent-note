#include <iostream>
#include <string>
#include <vector>
/*
 * base16编码：一个字节八位拆成两个半字节，每个字节用一个十六进制字符表示


 */
using namespace std;
//编码用的映射表
const string base16_enc_tab="0123456789ABCDEF";
int main(){
    string teststr="测试用于base16的字符串"; //中文编译为GBK
    
    //base16编码
    string base16str;
    //unsigned char和char的区别
    //8位一个字节
    //unsigned char 无符号字符在做算术运算不管符号
    //char第一位是符号位 二进制不能有正负号
    for(unsigned char c:teststr){ //对teststr里的每个字符c编码
        char h=c>>4; //移位丢弃低位0100 0001>>4 0000 0100
        char l=c&0b00001111; //按位与。取出低4位
        base16str+=base16_enc_tab[h];//用表查字符
        base16str+=base16_enc_tab[l];//0~5=>'0'~'9' 'A'~'F'
    }
    cout<<base16str<<endl;
    
    //base16解码
    string ostr;
    const vector<char>base16_enc_tab{
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1, //0~9
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1, //10~19
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1, //20~29
        -1,-1,-1,-1,-1,-1,-1,-1,-1,-1, //30~39
        -1,-1,-1,-1,-1,-1,-1,-1, //40~47
        0,1,2,3,4,5,6,7,8,9, //48~57，字符'0'~'9对应的ASCII码
        -1,-1,-1,-1,-1,-1,-1, //58~64
        10,11,12,13,14,15,   // 65~70，字符'A'~'F对应的ASCII码
    };
    for (int i=0;i<base16str.size();i+=2){
        char ch=base16str[i];
        char cl=base16str[i+1];
        //'A'=>10 '0'=>0 0~15 F:70
        //65=>10  48=>0
        unsigned char h=base16_enc_tab[ch];
        unsigned char l=base16_enc_tab[cl];
        //h 0000 1100  <<4 1100 0000
        //               1 0000 0011 h|1 =>1100 0011
        ostr+=(h<<4|l);//h左移4位，按位或，得到一个字节的字符c
    }
    cout<<ostr<<endl;

}