import os
import json
import openai
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod

@dataclass
class UserProfile:
    past_failures: List[str]
    available_time: int  # 每周可用额外时间（小时）
    skills: List[str]
    preferred_methods: List[str]  # 写文章、演讲、编程等

@dataclass
class Milestone:
    phase: str
    title: str
    deadline: str
    tasks: List[str]

@dataclass
class ActionCard:
    day: str
    task: str
    duration: int  # 分钟
    resources: List[str]

@dataclass
class GanttTask:
    id: str
    name: str
    start: str
    end: str
    progress: int
    dependencies: List[str]

class BaseAgent(ABC):
    def __init__(self, api_key: str):
        openai.api_key = api_key
    
    @abstractmethod
    def execute(self, input_data: Any) -> Any:
        pass

class SocraticQuestioner(BaseAgent):
    def execute(self, input_data: Dict[str, Any]) -> List[str]:
        user_goal = input_data["goal"]
        profile = input_data.get("profile", None)
        
        prompt = f"""
你是一位苏格拉底式提问专家。用户提出了一个模糊目标，请提出5-8个问题来帮助用户澄清目标。

用户目标：{user_goal}

已知用户信息（如果有）：
{json.dumps(profile.__dict__ if profile else {}, ensure_ascii=False, indent=2)}

请提出开放式问题，帮助用户明确：
1. 目标的具体范围和边界
2. 成功的衡量标准
3. 可用资源和约束条件
4. 潜在的障碍

请返回问题列表，每行一个问题。
"""
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        questions = response.choices[0].message.content.strip().split("\n")
        return [q.strip() for q in questions if q.strip()]

class ResistanceDiagnoser(BaseAgent):
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        past_failures = input_data["past_failures"]
        
        prompt = f"""
你是一位行为心理学专家。分析用户过往失败经历，识别可能导致半途而废的心理障碍。

用户过往失败经历：
{json.dumps(past_failures, ensure_ascii=False)}

请分析：
1. 主要的心理障碍类型（如：目标过大导致畏难、缺乏反馈机制、动力不足、拖延症等）
2. 每个障碍的具体表现
3. 针对每个障碍的克服建议

请以JSON格式输出，包含 barriers 和 suggestions 字段。
"""
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return json.loads(response.choices[0].message.content.strip())

class TaskDecomposer(BaseAgent):
    def execute(self, input_data: Dict[str, Any]) -> List[Milestone]:
        goal = input_data["goal"]
        constraints = input_data["constraints"]
        duration_weeks = input_data.get("duration_weeks", 24)
        
        prompt = f"""
你是一位目标拆解专家。使用逆向规划和OKR方法，将模糊目标拆解为4个阶段的里程碑。

目标：{goal}

约束条件：
{json.dumps(constraints, ensure_ascii=False, indent=2)}

时间跨度：{duration_weeks}周

每个里程碑应包含：
1. 阶段名称（如：探索期、学习期、实践期、成果期）
2. 阶段目标
3. 截止日期
4. 3-5个可在一小时内完成的最小可执行动作

请以JSON格式输出里程碑列表。
"""
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        milestones_data = json.loads(response.choices[0].message.content.strip())
        
        milestones = []
        for m in milestones_data:
            milestones.append(Milestone(
                phase=m["phase"],
                title=m["title"],
                deadline=m["deadline"],
                tasks=m["tasks"]
            ))
        return milestones

class ResourceMatcher(BaseAgent):
    def execute(self, input_data: Dict[str, Any]) -> Dict[str, List[str]]:
        task = input_data["task"]
        user_resources = input_data["resources"]
        
        prompt = f"""
你是一位资源匹配专家。根据用户的任务和已有的资源，推荐最相关的学习材料和联系人。

当前任务：{task}

用户已有资源：
{json.dumps(user_resources, ensure_ascii=False, indent=2)}

请推荐：
1. 与任务直接相关的教程或文章
2. 可能有帮助的联系人（如果资源中有相关联系人）
3. 其他有用的资源类型

请以JSON格式输出，包含 tutorials、articles、contacts 字段。
"""
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return json.loads(response.choices[0].message.content.strip())

class GanttChartGenerator:
    def generate(self, milestones: List[Milestone]) -> List[GanttTask]:
        tasks = []
        today = datetime.now()
        
        for i, milestone in enumerate(milestones):
            start_date = today + timedelta(weeks=i * 6)
            end_date = start_date + timedelta(weeks=6)
            
            tasks.append(GanttTask(
                id=f"phase_{i+1}",
                name=f"{milestone.phase}: {milestone.title}",
                start=start_date.strftime("%Y-%m-%d"),
                end=end_date.strftime("%Y-%m-%d"),
                progress=0,
                dependencies=[f"phase_{i}" if i > 0 else []]
            ))
            
            for j, task in enumerate(milestone.tasks):
                tasks.append(GanttTask(
                    id=f"task_{i+1}_{j+1}",
                    name=task[:30] + "..." if len(task) > 30 else task,
                    start=start_date.strftime("%Y-%m-%d"),
                    end=(start_date + timedelta(days=7)).strftime("%Y-%m-%d"),
                    progress=0,
                    dependencies=[f"phase_{i+1}"]
                ))
        
        return tasks

class ActionCardGenerator:
    def generate(self, milestones: List[Milestone]) -> List[ActionCard]:
        cards = []
        today = datetime.now()
        
        first_milestone = milestones[0] if milestones else None
        if not first_milestone:
            return cards
        
        week_days = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        tasks = first_milestone.tasks[:7]
        
        for i, day_offset in enumerate(range(7)):
            day_name = week_days[(today.weekday() + i) % 7]
            task = tasks[i] if i < len(tasks) else "复习本周进展"
            
            cards.append(ActionCard(
                day=day_name,
                task=task,
                duration=45,
                resources=[f"参考资料{i+1}"]
            ))
        
        return cards

class SocraticMentor:
    def __init__(self, api_key: str):
        self.questioner = SocraticQuestioner(api_key)
        self.diagnoser = ResistanceDiagnoser(api_key)
        self.decomposer = TaskDecomposer(api_key)
        self.resource_matcher = ResourceMatcher(api_key)
        self.gantt_generator = GanttChartGenerator()
        self.card_generator = ActionCardGenerator()
    
    def clarify_goal(self, user_goal: str, profile: Optional[UserProfile] = None) -> List[str]:
        return self.questioner.execute({
            "goal": user_goal,
            "profile": profile
        })
    
    def diagnose_resistance(self, past_failures: List[str]) -> Dict[str, Any]:
        return self.diagnoser.execute({
            "past_failures": past_failures
        })
    
    def decompose_goal(self, goal: str, constraints: Dict[str, Any], duration_weeks: int = 24) -> List[Milestone]:
        return self.decomposer.execute({
            "goal": goal,
            "constraints": constraints,
            "duration_weeks": duration_weeks
        })
    
    def match_resources(self, task: str, resources: Dict[str, List[str]]) -> Dict[str, List[str]]:
        return self.resource_matcher.execute({
            "task": task,
            "resources": resources
        })
    
    def generate_output(self, milestones: List[Milestone]) -> Dict[str, Any]:
        gantt_tasks = self.gantt_generator.generate(milestones)
        action_cards = self.card_generator.generate(milestones)
        
        return {
            "gantt_chart": gantt_tasks,
            "action_cards": action_cards,
            "milestones": milestones
        }
    
    def run_full_cycle(self, user_goal: str, user_profile: UserProfile, user_resources: Dict[str, List[str]]) -> Dict[str, Any]:
        questions = self.clarify_goal(user_goal, user_profile)
        diagnosis = self.diagnose_resistance(user_profile.past_failures)
        
        constraints = {
            "available_time_hours_per_week": user_profile.available_time,
            "skills": user_profile.skills,
            "preferred_methods": user_profile.preferred_methods,
            "identified_barriers": diagnosis["barriers"]
        }
        
        milestones = self.decompose_goal(user_goal, constraints)
        
        output = self.generate_output(milestones)
        
        for card in output["action_cards"]:
            card.resources = self.match_resources(card.task, user_resources).get("tutorials", [])[:2]
        
        return {
            "clarifying_questions": questions,
            "resistance_diagnosis": diagnosis,
            "milestones": milestones,
            "gantt_chart": output["gantt_chart"],
            "action_cards": output["action_cards"]
        }

def main():
    api_key = os.getenv("OPENAI_API_KEY", "your-api-key-here")
    mentor = SocraticMentor(api_key)
    
    user_profile = UserProfile(
        past_failures=[
            "曾经尝试学习Python，但因为项目太大而放弃",
            "计划每天健身但坚持不到一周"
        ],
        available_time=10,
        skills=["数据分析", "PPT制作"],
        preferred_methods=["写文章", "在线课程"]
    )
    
    user_resources = {
        "notes": ["Python入门笔记", "数据分析案例"],
        "bookmarks": ["AI学习路线图", "OKR方法论"],
        "contacts": ["前同事（AI工程师）", "技术社区群主"]
    }
    
    user_goal = "半年内转行AI领域"
    
    result = mentor.run_full_cycle(user_goal, user_profile, user_resources)
    
    print("=" * 70)
    print("【苏格拉底式澄清问题】")
    for i, q in enumerate(result["clarifying_questions"], 1):
        print(f"{i}. {q}")
    
    print("\n" + "=" * 70)
    print("【阻力诊断】")
    print("识别的障碍：")
    for barrier in result["resistance_diagnosis"]["barriers"]:
        print(f"- {barrier}")
    print("\n克服建议：")
    for suggestion in result["resistance_diagnosis"]["suggestions"]:
        print(f"- {suggestion}")
    
    print("\n" + "=" * 70)
    print("【四阶段里程碑】")
    for i, milestone in enumerate(result["milestones"], 1):
        print(f"\n阶段{i}: {milestone.phase}")
        print(f"目标: {milestone.title}")
        print(f"截止: {milestone.deadline}")
        print("最小可执行动作:")
        for task in milestone.tasks:
            print(f"  • {task}")
    
    print("\n" + "=" * 70)
    print("【下周行动卡片】")
    for card in result["action_cards"]:
        print(f"{card.day}: {card.task} ({card.duration}分钟)")
        if card.resources:
            print(f"    参考资源: {', '.join(card.resources)}")

if __name__ == "__main__":
    main()