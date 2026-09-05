// main.cpp —— 用户交互层
// 职责：提示 → 读一行命令 → 拆词 → 调用数据层函数 → 按结果回话。
// 本文件不直接碰 keys/values，也不关心数据怎么存。
#include "cache.h"
#include <iostream>
#include <sstream>
#include <string>
using namespace std;

// 帮助信息：纯输出，和数据处理无关
void printHelp() {
    cout << "可用命令:" << endl
         << "  insert <key> <value>   插入(同 key 可重复)" << endl
         << "  get    <key>           查询第一个同 key 的值" << endl
         << "  delete <key>           删除第一个同 key 的记录" << endl
         << "  help                   显示本帮助" << endl
         << "  exit                   退出程序" << endl;
}

// 交互主循环：只做 解析命令 + 调用数据层 + 反馈 三件事
void run() {
    while (true) {
        cout << "请输入命令:";
        string line;
        getline(cin, line);          // 从键盘读一整行命令

        stringstream ss(line);       // 一个词一个词地拆
        string action, key, value;
        ss >> action >> key >> value;

        if (action == "insert") {
            if (db_insert(key, value))
                cout << "插入成功" << endl;
            else
                cout << "key不能为空" << endl;
        }
        else if (action == "get") {
            string out;
            if (db_get(key, out))
                cout << out << endl;         // 数据层把值放进 out
            else
                cout << "未找到" << endl;
        }
        else if (action == "delete") {
            if (db_delete(key))
                cout << "删除成功" << endl;
            else
                cout << "删除失败，key不存在" << endl;
        }
        else if (action == "help") {
            printHelp();
        }
        else if (action == "exit") {
            cout << "已退出" << endl;
            break;
        }
        else {
            cout << "未知命令: " << action << "，输入 help 查看帮助" << endl;
        }
    }
}

int main() {
    run();
    return 0;
}
