package com.example.aiops;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication //这个注解表示这是一个Spring Boot应用程序的入口类
public class AiOpsMiniApplication {

    public static void main(String[] args) {
        SpringApplication.run(AiOpsMiniApplication.class, args); //这句启动服务

    }
}
