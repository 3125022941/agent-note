#include<iostream>
int main() {
	//vector和string直接转换
	//char * => vector<unsigned char>
	//char[] => vector<unsigned char>
	//string=> vector<unsigned char>
	const char* cstr{ 测试const chat * 到vector };
	//复制内容到vector，可以传递内存开始地址和结束地址
	//使用加法运算符移动指针 每加1移动一个类型大小的内容
	int size = strlen(cstr);//字符串长度，不包括结尾\0

	//一、数据开始的内存  二、数据最后内存的下一位
	//\0的下一位 
	vector<unsigned char> data（cstr,cstr+size+1）;
	cout << data.size() << endl;
	cout << data.data() << endl;
	char astr[]{ "测试数组到vector" };
	data.clear(); //清空vector

}