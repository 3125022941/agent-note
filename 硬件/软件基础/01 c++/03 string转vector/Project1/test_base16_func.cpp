#include<iostream>
#include<vector>
#include<string>
#include"base16.h"
using namespace std;
int main() {
	//vector和string直接转换
	//char * => vector<unsigned char>
	//char[] => vector<unsigned char>
	//string=> vector<unsigned char>
	const char* cstr{"测试const chat * 到vector"};
	//复制内容到vector，可以传递内存开始地址和结束地址
	//使用加法运算符移动指针 每加1移动一个类型大小的内容
	int size = strlen(cstr);//字符串长度，不包括结尾\0

	//一、数据开始的内存  二、数据最后内存的下一位
	//\0的下一位 
	vector<unsigned char> data(cstr,cstr+size+1);
	cout << data.size() << endl;
	cout << data.data() << endl;
	char astr[]{ "测试数组到vector" };
	data.clear(); //清空vector
	//重新申请内存并复制内容
	data.assign(astr, &astr[sizeof(astr)]);
	cout << data.size() << endl;
	cout << data.data() << endl;
	
	string str{ "测试string到vector" };
	data.clear(); //清空空间标识，不一定释放空间
	data.assign(str.begin(), str.end());
	data.push_back('\0'); //添加结尾符
	cout << data.size() << endl;
	cout << data.data() << endl;

	//vector转换成string
	string outstr(data.begin(), data.end());
	cout << "outstr=" << outstr << endl;

	//base16编码
	{
		string teststr = "测试base16数据";
		vector<unsigned char>data(teststr.begin(),teststr.end());
		data.push_back('\0');
		auto base16str=Base16Encode(data);
		cout << "base16:" << base16str << endl;

		auto resdata = Base16Decode(base16str);
		cout << "解码之后：" << resdata.data() << endl;
	}
}
