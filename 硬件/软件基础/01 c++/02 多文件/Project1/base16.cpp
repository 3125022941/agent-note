//保证单个cpp只复制一次
//不能保证.h在项目中只编译一次

#include "base16.h"
#include<iostream>
using namespace std;
//全局变量的定义
int gcount;

//函数定义 声明有默认值，定义不要设置
int TestFunc(int index, int x, int y) {
	cout<<index<<" "<<x
		<< ":" << y << endl;
	return 0;
}