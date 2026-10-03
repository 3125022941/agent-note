#include <iostream>
#include <string>
#include <vector>
using namespace std;
//三个npc 
class Npc{
    public:
    string name_;
    int health_=100;
    void Attack(int atk){
        health_=health_-atk;
        cout<<name_<<"被攻击了"<<endl<<"-"<<atk<<endl;
    }

};
//类型名称 首字母大写 每个单词首字母大写
//类型是名词
class MyClass{
    public:
    //成员变量
    int x{0}; //4字节
    int y{0}; //4字节
    char name[16]{"myclass name"}; //4+4+16=24字节

    //成员函数
    void Testln(int v){ //内联函数
        //普通成员函数可以访问 私有的静态成员变量
        count++;
        //this指针存放当前类对象的地址
        cout<<"this addr="<<(long long)this<<endl;
        x+=v;
        y+=v;
        cout<<"inline="<<x<<":"<<y<<endl;
        cout<<name<<endl;
        //this->Test(20);
        //Test(30);
        //(*this).Test(40); this指针变对象
    }
    void Test(int v); //成员函数声明

    //静态成员变量声明
    static int size;
    
    //静态成员函数
    static void TestStatic(){
        //没有this指针 不能访问非静态成员变量
        count++;
        cout<<"Test Static"<<endl;
    }
    //静态成员函数应用场景1
    //单件模式 类的对象只存在一份
    static MyClass& instance(){ // 类型+函数名
        static MyClass mc; //静态对象 只创建一次
        cout<<"instance"<<endl;
        return mc;
    }
    //静态成员函数应用场景2
    //成员函数封装成普通函数
    //静态成员函数可以访问私有成员
    static void RunStatic(MyClass&obj){
       obj.Run(); 
    }
private: //私有只有成员函数可以访问
    static int count;
    void Run(){cout<<"MyClass Run"<<endl;}
};

//静态成员变量定义
int MyClass::size=0;
//静态成员变量的定义（分配内存+初始化）
int MyClass::count=0;

//成员函数定义
void MyClass::Test(int v){ 
    x+=v;
    y+=v;
    cout<<x<<":"<<y<<endl;
    cout<<name<<endl;
    //cout<<this->name<<endl;
   
}

int main(){
    {
        MyClass::instance().Test(100); 
        MyClass::size++;
        cout<<"MyClass::size="<<MyClass::size<<endl;
        MyClass mc;
        MyClass::RunStatic(mc);
        MyClass::TestStatic();
      return 0;

    }
    MyClass mcf;
    mcf.Testln(10); //调用内联函数
    mcf.Test(10); //调用非内联函数
    cout<<"mcf addr="<<(long long)&mcf<<endl; //this指针等同于对象地址



    Npc npc1;
    npc1.name_="class npc1";
    
    Npc npc2;
    npc2.name_="class npc2";
    npc1.Attack(10);
    npc2.Attack(10);

    MyClass mc1; //栈区对象
    //24
    cout<<sizeof(mc1)<<"|"<<sizeof(MyClass)<<endl;
    //访问成员变量，对象+.
    cout<<"mc1.name="<<mc1.name<<endl;
    cout<<"mc1.x="<<mc1.x<<endl;
    
    //创建MyClass对象，让指针mc2指向它
    MyClass*mc2=new MyClass;//堆区对象指针
    mc2->x=100;  
    cout<<"mc2->x="<<mc2->x<<endl;
    cout<<(*mc2).x<<endl;
    delete mc2;//用完就释放啊，不然会内存泄漏
    MyClass *mc3=&mc1; //对象转指针

    //自定义类型赋值
    MyClass mc4;
    mc1.x=99;
    mc4=mc1;//复制mc1的所有成员变量到mc4
    cout<<"mc4.x="<<mc4.x<<endl;
    
    
    // //指针
    // MyClass*mc2=new MyClass();
    // mc2->x=100;
    // cout<<"mc2->x="<<mc2->x<<endl;
}