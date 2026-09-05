#include "base16.h"
#include<iostream>

using namespace std;
//��̬ȫ�ֱ�����������cpp�ļ�
static const string enc_tab{ "0123456789ABCDEF" };
static const vector<char>dec_tab{
	-1,-1,-1,-1,-1,-1,-1,-1,-1,-1, //0~9
		-1,-1,-1,-1,-1,-1,-1,-1,-1,-1, //10~19
		-1,-1,-1,-1,-1,-1,-1,-1,-1,-1, //20~29
		-1,-1,-1,-1,-1,-1,-1,-1,-1,-1, //30~39
		-1,-1,-1,-1,-1,-1,-1,-1, //40~47
		0,1,2,3,4,5,6,7,8,9, //48~57���ַ�'0'~'9��Ӧ��ASCII��
		-1,-1,-1,-1,-1,-1,-1, //58~64
		10,11,12,13,14,15,   // 65~70���ַ�'A'~'F��Ӧ��ASCII��
};

//base16����
///@return ����base16������ַ���  data������Ҫ����Ķ���������
std::string Base16Encode(const std::vector<unsigned char>& data) {
	std::string res;
	for(unsigned char c:data){
		char h = c >> 4;
		char l = c & 0b00001111;
		res += enc_tab[h];
		res += enc_tab[l];
	}
	return res;
}

//base16 ����
//���� data:��Ҫ�����base16�����ַ�����������ı���
//����ԭʼ�Ķ���������
std::vector<unsigned char>Base16Decode(const std::string &str){
	if (str.size() % 2 != 0)
	{
		cerr << "base16 string is error" << endl;
		return {};
	}
	std::vector<unsigned char> res;
	for (int i = 0; i < str.size(); i += 2) {
		char ch = str[i];
		char cl = str[i + 1];
		unsigned char h = dec_tab[ch];
		unsigned char l = dec_tab[cl];
		res.push_back (h << 4 | l);

	}
	
return res;
}