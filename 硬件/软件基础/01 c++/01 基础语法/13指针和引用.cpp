#include <iostream>
using namespace std;
//指针和引用作为参数  减少复制
void TestParaPtr(const int *x,const int *y){ //参数是指针，接受地址&x
    cout<<"TestParaPtr:"<<*x<<":"<<*y<<endl; //解引用，值
    cout<<"addr:"<<x<<":"<<y<<endl; //打印地址
}

//复制x，y一份给函数内的形参
//形参和实参是两个不同的变量，只是值相同，地址不同
void TestPara(const int x,const int y){ 
    cout<<"TestPara:"<<x<<":"<<y<<endl;
    cout<<"addr:"<<&x<<":"<<&y<<endl;
}

//引用作为参数  减少复制
//形参和实参是同一个变量，只是值不同，地址相同
void TestParaRef(int &x,int &y){
    cout<<"TestParaRef:"<<x<<":"<<y<<endl;
    cout<<"addr:"<<&x<<":"<<&y<<endl;
}
//2 使用引用和指针，实现返回多参数
void GetPosPtr(int*x,int*y){
    *x=800;
    *y=600;
}

void GetPosRef(int&x,int&y){
    x=800;
    y=600;
}
//指针和引用在返回值的作用
//返回内部空间
//全局变量  全局静态变量  堆区变量
//引用和指针都不能返回栈区变量
//返回指针版本
int*GetPostPtr(){
    //局部静态变量
    static int pos{0};
    //return &x;   //错误 不能返回栈区变量（函数结束就销毁）
    return &pos;
}
//返回引用版本
int&GetPostRef(){
    static int refpos{0};
    return refpos;
}
int main(){
    int x=1920;
    int y=1080;
    cout<<"addr:"<<&x<<":"<<&y<<endl;
    cout<<"main:"<<x<<":"<<y<<endl;
    
    TestParaPtr(&x,&y); //
    TestPara(x,y);
    TestParaRef(x,y);
    GetPosPtr(&x,&y);
    cout<<"GetPosPtr:"<<x<<":"<<y<<endl;
    GetPosRef(x,y);
    cout<<"GetPosRef:"<<x<<":"<<y<<endl;

    auto pos=GetPostPtr();
    cout<<"pos="<<pos<<endl;
    (*pos)++; //解引用->指向静态变量，值+1
    pos=GetPostPtr();
    cout<<"pos="<<*pos<<endl;
    //返回引用的函数可以直接绑定，也能修改static变量
    auto &rpos=GetPostRef();
    cout<<"rpos="<<rpos<<endl;
    rpos++;
    cout<<"rpos+1="<<rpos<<endl;
    
    //auto* 从返回指针的函数拿指针
    auto *posPtr=GetPostPtr();
    cout<<"posPtr="<<posPtr<<endl;
    (*posPtr)+=10;
    cout<<"posPtr值="<<*posPtr<<endl;

    rpos+=10;
    auto &rpos2=GetPostRef();
    cout<<"rpos2="<<rpos2<<endl;

}