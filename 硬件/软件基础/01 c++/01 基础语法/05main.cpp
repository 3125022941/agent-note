#include <iostream>
using namespace std;
int main(int argc,char* argv[]){
   cout<<"argc="<<argc<<endl;
   //访问argv字符串数组中的内容
   //从0开始是第一个字符串
   //第一个参数是执行程序完整路径
   cout<<"argc[0]="<<argv[0]<<endl;
   //第二个参数是用户传递
   //./testmain debug info
   if(argc>1)
   {cout<<"argc[1]="<<argv[1]<<endl;}
   if(argc>2)
   {cout<<"argc[2]="<<argv[2]<<endl;}

}