"""
FastAPI 后端 - GitHub 项目学习 Agent Web 界面
"""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from analyzer import ProjectAnalyzer
from github_fetcher import GitHubFetcher
from llm_client import LLMClient

load_dotenv()

app = FastAPI(title="GitHub Learning Agent", version="0.2")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

fetcher = GitHubFetcher(cache_dir="./repos_cache")
analyzer = ProjectAnalyzer()

_llm_client = None


def get_llm_client() -> LLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client


class AnalyzeRequest(BaseModel):
    repo_url: str
    force: bool = False


class ExplainRequest(BaseModel):
    code: str
    language: str = ""
    context: str = ""


_project_cache = {}


@app.post("/api/projects/analyze")
async def analyze_project(req: AnalyzeRequest):
    """分析 GitHub 项目"""
    try:
        owner, repo = fetcher.parse_repo_url(req.repo_url)
        project_id = f"{owner}/{repo}"

        local_path = fetcher.clone_repo(req.repo_url, force=req.force)
        repo_info = fetcher.get_repo_info(req.repo_url)
        file_tree = fetcher.get_file_tree(local_path, max_depth=4, max_files=150)
        file_contents = fetcher.read_multiple_files(local_path, max_files=10)
        analysis = analyzer.analyze(file_tree, file_contents)

        _project_cache[project_id] = {
            "local_path": local_path,
            "repo_info": repo_info,
            "file_tree": file_tree,
            "analysis": analysis,
            "file_contents": file_contents,
        }

        return {
            "project_id": project_id,
            "repo_info": repo_info,
            "file_tree": file_tree,
            "analysis": analysis,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/projects/{project_id}/tree")
async def get_file_tree(project_id: str):
    """获取项目文件树"""
    if project_id not in _project_cache:
        raise HTTPException(status_code=404, detail="项目不存在，请先分析")

    return {"file_tree": _project_cache[project_id]["file_tree"]}


@app.get("/api/projects/{project_id}/file")
async def get_file(project_id: str, path: str):
    """读取文件内容"""
    if project_id not in _project_cache:
        raise HTTPException(status_code=404, detail="项目不存在，请先分析")

    local_path = _project_cache[project_id]["local_path"]
    file_path = Path(local_path) / path

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    if not file_path.is_file():
        raise HTTPException(status_code=400, detail="路径不是文件")

    content = fetcher.read_file(str(file_path))

    ext = file_path.suffix.lower()
    lang_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.jsx': 'javascript',
        '.tsx': 'typescript',
        '.html': 'html',
        '.css': 'css',
        '.json': 'json',
        '.yaml': 'yaml',
        '.yml': 'yaml',
        '.md': 'markdown',
        '.java': 'java',
        '.go': 'go',
        '.rs': 'rust',
    }

    return {
        "content": content,
        "path": path,
        "language": lang_map.get(ext, 'plaintext'),
    }


@app.get("/api/projects/{project_id}/info")
async def get_project_info(project_id: str):
    """获取项目信息"""
    if project_id not in _project_cache:
        raise HTTPException(status_code=404, detail="项目不存在")

    return {
        "repo_info": _project_cache[project_id]["repo_info"],
        "analysis": _project_cache[project_id]["analysis"],
    }


@app.post("/api/explain")
async def explain_code(req: ExplainRequest):
    """AI 讲解代码"""
    try:
        client = get_llm_client()

        prompt = f"""请用通俗易懂的语言讲解以下代码，适合零基础学习者理解。

编程语言：{req.language or '未知'}
上下文：{req.context or '无'}

代码：
```
{req.code[:5000]}
```

请讲解：
1. 这段代码做什么
2. 关键概念解释
3. 核心逻辑拆解
4. 学习建议

用 Markdown 格式回答。"""

        response = client.client.chat.completions.create(
            model=client.model,
            messages=[
                {
                    "role": "system",
                    "content": "你是一个耐心的编程老师，善于用简单的语言解释复杂概念。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=2000,
        )

        return {"explanation": response.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/projects/{project_id}/notes")
async def get_learning_notes(project_id: str):
    """生成并获取学习笔记"""
    if project_id not in _project_cache:
        raise HTTPException(status_code=404, detail="项目不存在")

    project = _project_cache[project_id]

    try:
        client = get_llm_client()
        notes = client.generate_learning_notes(
            repo_info=project["repo_info"],
            file_tree=project["file_tree"],
            analysis=project["analysis"],
            file_contents=project["file_contents"],
        )

        notes_dir = Path("./output/learning_notes")
        notes_dir.mkdir(parents=True, exist_ok=True)
        safe_name = project_id.replace('/', '_')
        notes_path = notes_dir / f"{safe_name}_学习笔记.md"
        notes_path.write_text(notes, encoding='utf-8')

        return {"notes": notes, "saved_path": str(notes_path)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 首页路由 - 必须在 mount 之前定义
@app.get("/")
async def serve_index():
    static_dir = Path(__file__).parent / "static"
    index_path = static_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"error": "index.html not found"}

# 静态文件挂载
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "github-learning-agent"}


def main():
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8765)


if __name__ == "__main__":
    main()
