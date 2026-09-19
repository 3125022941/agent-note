#include <iostream>
using namespace std;
//有些特定数据类型，需要用具体化方式做特殊实现

//对比两个数据是否相等函数
template<class T>
bool myCompare(T a,T b){
    if(a==b){
        return true;
    }
    return false;
}
void test01(){
    int a=10;
    
}