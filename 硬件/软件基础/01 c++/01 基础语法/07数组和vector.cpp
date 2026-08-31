#include <iostream>
using namespace std;
#include <vector>
int main(){
    //栈区数组
    {
        //类型 变量名[数组数量]
        //数组的值全部初始化为0
        int arr1[4]{0};
        cout<<sizeof(arr1)<<endl; //sizeof栈区数组获得内存字节数，4*4=16
        cout<<sizeof(arr1)/sizeof(int)<<endl;

        char arr2[10]{"test"};
        cout<<arr2<<endl;
        string arr3[]{"str01","str02"};//不传数组大小
        cout<<sizeof(arr3)/sizeof(string)<<endl;

        //用编译时能确定的常量，变量不可以
        int size=10;
        const int csize=10; //运行时常量由变量决定，则不可以
        constexpr int csize2=10;
        int arr4[csize]{0};
        int arr5[csize]{0};

        int arr6[]={1,2,3,4,5,6,7,8,9,10};
        arr6[1]=20;
        //数组变量存放数组首地址
        cout<<"arr6=\t"<<(long long)arr6<<endl;
        cout<<"arr6[0]=\t"<<arr6[0]<<endl;
        cout<<"&arr6[0]=\t"<<(long long)&arr6[0]<<endl;
        cout<<"&arr6[1]=\t"<<(long long)&arr6[1]<<endl;//int 4个字节
        cout<<"&arr6[2]=\t"<<(long long)&arr6[2]<<endl;

        //数组的遍历
        for(int i=0;i<sizeof(arr6)/sizeof(int);i++){
            cout<<arr6[i]<<"";
        cout<<endl;
        }
        //c++11后的遍历数组
        for(auto c:arr6)    
            cout<<c<<"";
        cout<<endl;
        
        //堆区数组
        {
            //堆区分配的空间，必须手动释放
            int* narr=new int[4]{0};
            cout<<"sizeof(narr)="<<sizeof(narr)<<endl;
            delete[] narr; //delete[]删除数组空间
            
            //堆区空间大小，可由用户动态指定
            delete [] narr;
            
            //栈区复制到堆区
            int arr[]={1,2,3,4,5,6};
            int cout=sizeof(arr)
        }

    }
}
