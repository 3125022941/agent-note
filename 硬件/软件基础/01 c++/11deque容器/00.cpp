#include <iostream>
using namespace std;
#include<deque>
void printDeque(const deque<int> &dl){
    //只读迭代器，容器不能被修改
    for(deque<int>::const_iterator it=dl.begin();it!=dl.end();it++){
        cout<<*it<<" ";
    }
    cout<<endl;
}
void test01(){
    deque<int>dl;
    for(int i=0;i<10;i++){
        dl.push_back(i);
    }
    printDeque(dl);
    //区间
    deque<int>d2(dl.begin(),dl.end());
    printDeque(d2);
    //
    deque<int>d3(10,100);
    printDeque(d3);
    //拷贝构造
    deque<int>d4(d3);
    printDeque(d4);
}
int main(){
    test01();
    return 0;
}