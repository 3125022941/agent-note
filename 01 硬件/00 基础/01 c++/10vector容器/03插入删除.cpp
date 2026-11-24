#include <iostream>
using namespace std;
#include <vector>
void printVector(vector<int> &v){
    for(vector<int>::iterator it=v.begin();it!=v.end();it++){
        cout<<*it<<" ";
    }
    cout<<endl; 
}
void test01(){
    vector<int>v1;
    //尾插法
    v1.push_back(100);
    v1.push_back(200);
    v1.push_back(300);
    printVector(v1);
    //尾删法
    v1.pop_back();
    printVector(v1);
    //插入 第一个参数你是迭代器，这里是头插入了
    v1.insert(v1.begin(),1000);
    printVector(v1);
    v1.insert(v1.begin(),2,2000);
    printVector(v1);

    //删除 第一个参数你是迭代器
    v1.erase(v1.begin());
    printVector(v1);
    //清空
    v1.erase(v1.begin(),v1.end());
    v1.clear();
    printVector(v1);
}
int main(){
    test01();
    return 0;
}