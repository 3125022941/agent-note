// cache.cpp —— 数据处理层实现
// 职责：键值数据怎么存、怎么增删查。
// 本文件不出现 cin/cout，不负责和用户打交道（纯数据处理）。
//
// 数据(keys/values)是本文件"私有"的全局变量，且没有写进 cache.h：
// main.cpp 根本看不到它们，只能通过 cache.h 的函数操作 —— 信息隐藏。
#include "cache.h"
#include <string>
#include <vector>
using namespace std;

// 两条 vector 按下标一一对应：keys[i] <-> values[i]
// static 让它们只在当前文件(cache.cpp)内可见，外部无法直接访问
static vector<string> keys;
static vector<string> values;

bool db_insert(const string& key, const string& value) {
    if (key.empty())
        return false;           // key 为空，拒绝插入
    keys.push_back(key);        // 与原版一致：同 key 可重复插入
    values.push_back(value);
    return true;
}

bool db_get(const string& key, string& out_value) {
    for (int i = 0; i < static_cast<int>(keys.size()); i++) {
        if (keys[i] == key) {
            out_value = values[i];   // 用引用参数把结果带出去
            return true;
        }
    }
    return false;
}

bool db_delete(const string& key) {
    for (int i = 0; i < static_cast<int>(keys.size()); i++) {
        if (keys[i] == key) {
            keys.erase(keys.begin() + i);     // 删除下标 i 的元素
            values.erase(values.begin() + i);
            return true;
        }
    }
    return false;
}
