#include <iostream>
using namespace std;
#include <deque>
//两端操作
void printDeque(const deque<int> &dl){
    //只读迭代器，容器不能被修改
    for(deque<int>::const_iterator it=dl.begin();it!=dl.end();it++){
        cout<<*it<<" ";
    }
    cout<<endl;
}
void test01(){
    deque<int>d1;
    //尾插
    d1.push_back(100);
    d1.push_back(200);
    printDeque(d1);
    //头插
    d1.push_front(100);
    printDeque(d1);
    //尾删
    d1.pop_back();
    printDeque(d1);
    //头删
    d1.pop_front();
    printDeque(d1);
}
void test02(){
    deque<int>d1;
    d1.push_back(100);
    d1.push_back(200);
    d1.push_front(100);
    d1.push_front(200);
    printDeque(d1);

    //insert
    d1.insert(d1.begin(),1000);
    printDeque(d1);
    d1.insert(d1.end(),1000);
    printDeque(d1);

    //按照区间进行插入
    deque<int>d2;
    d2.push_back(1);
    d2.push_back(2);
    d2.push_back(3);
    d1.insert(d1.begin(),d2.begin(),d2.end());
    printDeque(d1);
}
void test03(){
    deque<int>d1;
    d1.push_back(100);
    d1.push_back(200);
    d1.push_front(100);
    d1.push_front(200); 
     printDeque(d1);
    //删除
    deque<int>::iterator it=d1.begin();//迭代器可以偏移
    it++;
    d1.erase(it);
    printDeque(d1);
    //按照区间方式删除
    d1.erase(d1.begin(),d1.end()); //d1.clear()
    printDeque(d1);
   
}
int main(){
    //test01();
    //test02();
    test03();
    return 0;
}