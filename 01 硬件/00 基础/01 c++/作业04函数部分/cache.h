// cache.h —— 数据处理层的接口声明
// 只声明函数，不暴露 keys/values 数据的任何细节（信息隐藏）
// 用户交互层(main.cpp)只能通过这里的函数操作数据
#pragma once
#include <string>

// 插入：key 为空则失败；否则追加一条记录并返回 true
bool db_insert(const std::string& key, const std::string& value);

// 查询：找到第一个同 key 的记录，值通过 out_value 带出，返回 true；
// 找不到返回 false，不修改 out_value
bool db_get(const std::string& key, std::string& out_value);

// 删除：删掉第一个同 key 的记录，返回 true；找不到返回 false
bool db_delete(const std::string& key);
