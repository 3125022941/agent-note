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
    for(int i=0;i<10;i++){
        v1.push_back(i);
    }
    vector<int>v2;
    for(int i=10;i>0;i--){
        v2.push_back(i);
    }
    cout<<"互换前："<<endl;
    printVector(v1);
    printVector(v2);
    cout<<"互换后："<<endl;
    v1.swap(v2);
    printVector(v1);
    printVector(v2);
}
//巧用swap收缩内存空间
void test02(){
    vector<int>v;
    for(int i=0;i<10000;i++){
        v.push_back(i);
    }
    cout<<"v的容量为:"<<v.capacity()<<endl;
    cout<<"v的大小为:"<<v.size()<<endl;

    v.resize(3);
    cout<<"v的容量为:"<<v.capacity()<<endl;
    cout<<"v的大小为:"<<v.size()<<endl;
    vector<int>(v).swap(v); //匿名对象x与v互换 ,匿名对象当执行完后会被销毁
    cout<<"v的容量为:"<<v.capacity()<<endl;
    cout<<"v的大小为:"<<v.size()<<endl;

}

int main(){
    //test01();
    test02();
    return 0;
}