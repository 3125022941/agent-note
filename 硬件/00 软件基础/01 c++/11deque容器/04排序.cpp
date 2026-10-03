#include <iostream>
using namespace std;
#include <deque>
#include <algorithm>
void printDeque(const deque<int> &dl){
    //只读迭代器，容器不能被修改
    for(deque<int>::const_iterator it=dl.begin();it!=dl.end();it++){
        cout<<*it<<" ";
    }
    cout<<endl;
}
void test01(){
    deque<int>d;
    d.push_back(10);
    d.push_back(20);
    d.push_back(30);
    d.push_front(100);
    d.push_front(200);
    d.push_front(300);
    printDeque(d);
    //300 200 100 10 20 30
    sort(d.begin(),d.end());
    cout<<"排序后："<<endl;
    printDeque(d);
}
int main(){
    test01();
    return 0;
}