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
    if(dl.empty()){
        cout<<"dl为空"<<endl;
    }else{
        cout<<"dl不为空"<<endl;
        cout<<"dl的大小为="<<dl.size()<<endl; //deque没有容量的概念
    }
    //resize调整大小
    dl.resize(5);
    printDeque(dl);
    cout<<"dl的大小为="<<dl.size()<<endl; //调整大小后，容器大小会改变，但是元素个数不会改变

}
int main(){
    test01();
    return 0;
}