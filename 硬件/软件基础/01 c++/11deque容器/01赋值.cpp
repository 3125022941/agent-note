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
    //=赋值
    deque<int>dl2=dl;
    printDeque(dl2);
    //assign赋值
    deque<int>dl3;
    dl3.assign(dl.begin(),dl.end());
    printDeque(dl3);
    //
    deque<int>dl4;
    dl4.assign(10,100);
    printDeque(dl4);
    
}
int main(){
    test01();
    return 0;
}