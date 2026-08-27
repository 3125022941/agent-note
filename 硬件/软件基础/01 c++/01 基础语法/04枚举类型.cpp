#include <iostream>
using namespace std;
//传统枚举类型
enum 枚举类型名{
    枚举值1,//默认0
    枚举值2,
    枚举值3=1000,
};
enum Status{
    PLAY,
    PAUSE,
    STOP,
    END,
};
int main(){
    枚举类型名 ev1{枚举值1};
    cout << ev1 << endl;
    cout<<"枚举值2="<<枚举值2<<endl;
    cout<<"枚举值3="<<枚举值3<<endl;

    Status status{STOP};
    if(status==STOP){
        cout<<"status="<<status<<endl;
    }
    if (status==PLAY){
        cout<<"Playing"<<endl;
    }
    return 0;
}