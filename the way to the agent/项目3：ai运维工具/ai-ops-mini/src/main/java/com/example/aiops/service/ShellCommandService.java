package com.example.aiops.service;

import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import java.util.concurrent.TimeUnit;

@Service
public class ShellCommandService {

    private static final Set<String> ALLOWED_COMMANDS = Set.of("pwd", "date", "whoami", "ls"); //白名单

    public String execute(String command) {
        String normalizedCommand = normalize(command); //command传入normalize
        
        //检查是否允许
        if (!ALLOWED_COMMANDS.contains(normalizedCommand)) {
            return "命令不允许执行：" + command;
        }

        //创建系统进程
        ProcessBuilder processBuilder = new ProcessBuilder("bash", "-lc", normalizedCommand);
        processBuilder.redirectErrorStream(true);

        try {
            Process process = processBuilder.start();
            //等待命令执行完成，最多等待5秒
            boolean finished = process.waitFor(5, TimeUnit.SECONDS);
            if (!finished) {
                process.destroyForcibly();
                return "命令执行超时";
            }

            try (BufferedReader reader = new BufferedReader(
                    new InputStreamReader(process.getInputStream(), StandardCharsets.UTF_8))) {
                StringBuilder output = new StringBuilder();
                String line;
                
                //读取命令结果
                while ((line = reader.readLine()) != null) {
                    output.append(line).append(System.lineSeparator());
                }
                return output.toString().trim();
            }
        } catch (Exception e) {
            return "命令执行失败：" + e.getMessage();
        }
    }

    private String normalize(String command) {
        if (command == null) {
            return "";
        }
        return command.trim(); //trim（）删除字符串两端空白
    }
}
