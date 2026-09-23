#include <iostream>
using namespace std;
#include <vector>

void test01(){
    vector<int>v;

    //利用reserve预留空间
    v.reserve(100000);

    int num=0;//统计开辟次数
    int *p=NULL;//
    for(int i=0;i<10000;i++){\
        v.push_back(i);
        if(p!=&v[0]){ //开劈内存指向首地址的指针会失效
            p=&v[0];
            num++;
        }
    }
    cout<<"num="<<num<<endl;
}
int main(){
    test01();
    return 0;
}