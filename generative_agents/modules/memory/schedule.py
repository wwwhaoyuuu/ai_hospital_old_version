"""generative_agents.memory.schedule"""

from modules import utils


class Schedule:
    """日程表类
    
    管理智能体的日常活动计划，包括创建、查询和分解计划。
    """
    
    def __init__(self, create=None, daily_schedule=None, diversity=5, max_try=5):
        """初始化日程表实例
        
        Args:
            create: 创建日期，如果为None则不设置创建日期
            daily_schedule: 日程安排列表，如果为None则创建空列表
            diversity: 多样性参数，影响日程规划
            max_try: 最大尝试次数
        """
        if create:
            self.create = utils.to_date(create)
        else:
            self.create = None
        self.daily_schedule = daily_schedule or []
        self.diversity = diversity
        self.max_try = max_try

    def abstract(self):
        """生成日程表的摘要信息
        
        Returns:
            包含日程安排时间段和描述的字典
        """
        def _to_stamp(plan):
            start, end = self.plan_stamps(plan, time_format="%H:%M")
            return "{}~{}".format(start, end)

        des = {}
        for plan in self.daily_schedule:
            stamp = _to_stamp(plan)
            if plan.get("decompose"):
                s_info = {_to_stamp(p): p["describe"] for p in plan["decompose"]}
                des[stamp + ": " + plan["describe"]] = s_info
            else:
                des[stamp] = plan["describe"]
        return des

    def __str__(self):
        """返回日程表的字符串表示
        
        Returns:
            格式化后的日程表信息
        """
        return utils.dump_dict(self.abstract())

    
    def add_plan(self, describe, duration, start_time=None, decompose=None):
        """添加或更新计划到日程表
        
        Args:
            describe: 计划描述
            duration: 计划持续时间（分钟）
            start_time: 计划开始时间（分钟），默认为None（添加到末尾）
            decompose: 计划分解的子计划列表，默认为None
            
        Returns:
            更新后的计划字典
        """
        if start_time is None:
            # 传统添加逻辑：添加到日程表末尾
            if self.daily_schedule:
                last_plan = self.daily_schedule[-1]
                start = last_plan["start"] + last_plan["duration"]
            else:
                start = 0
            idx = len(self.daily_schedule)
        else:
            # 查找并更新现有计划
            idx = next((i for i, plan in enumerate(self.daily_schedule) if plan["start"] == start_time), None)
            if idx is not None:
                # 覆盖现有计划
                self.daily_schedule[idx] = {
                    "idx": idx,
                    "describe": describe,
                    "start": start_time,
                    "duration": duration,
                    "decompose": decompose or {},
                }
                return self.daily_schedule[idx]
            else:
                # 没有找到对应时间点的计划，添加为新计划
                start = start_time
                idx = len(self.daily_schedule)
        
        # 添加新计划
        self.daily_schedule.append(
            {
                "idx": idx,
                "describe": describe,
                "start": start,
                "duration": duration,
                "decompose": decompose or {},
            }
        )
        return self.daily_schedule[-1]


    
    def current_plan(self):
        """获取当前正在执行的计划
        
        根据当前时间确定应该执行的计划和子计划
        
        Returns:
            包含当前计划和子计划的元组
        """
        total_minute = utils.get_timer().daily_duration()
        for plan in self.daily_schedule:
            if self.plan_stamps(plan)[1] <= total_minute:
                continue  # 跳过已完成的计划
            for de_plan in plan.get("decompose", []):
                if self.plan_stamps(de_plan)[1] <= total_minute:
                    continue  # 跳过已完成的子计划
                return plan, de_plan
            return plan, plan
        last_plan = self.daily_schedule[-1]
        return last_plan, last_plan  # 如果所有计划都已完成，返回最后一个计划

    def plan_stamps(self, plan, time_format=None):
        """获取计划的开始和结束时间戳
        
        Args:
            plan: 计划字典
            time_format: 时间格式字符串，如果为None则返回分钟数
            
        Returns:
            包含开始和结束时间的元组
        """
        def _to_date(minutes):
            return utils.get_timer().daily_time(minutes).strftime(time_format)

        start, end = plan["start"], plan["start"] + plan["duration"]
        if time_format:
            start, end = _to_date(start), _to_date(end)
        return start, end

    def decompose(self, plan):
        """判断计划是否需要分解为子计划
        
        根据计划描述和持续时间判断是否需要分解
        
        Args:
            plan: 计划字典
            
        Returns:
            布尔值，表示是否需要分解
        """
        d_plan = plan.get("decompose", {})
        if len(d_plan) > 0:
            return False  # 已经分解过的计划不再分解
        describe = plan["describe"]
        if "sleep" not in describe and "bed" not in describe:
            return True
        if "睡" not in describe and "床" not in describe:
            return True
        if "sleeping" in describe or "asleep" in describe or "in bed" in describe:
            return False  # 睡觉类活动通常不需要分解
        if "睡" in describe or "床" in describe:
            return False
        if "sleep" in describe or "bed" in describe:
            return plan["duration"] <= 60  # 短时间的睡眠相关活动可能需要分解
        if "睡" in describe or "床" in describe:
            return plan["duration"] <= 60
        return True

    def scheduled(self):
        """检查日程表是否已为当天安排
        
        比较创建日期与当前日期，确定日程表是否需要更新
        
        Returns:
            布尔值，表示日程表是否已为当天安排
        """
        if not self.daily_schedule:
            return False
        return utils.get_timer().daily_format() == self.create.strftime("%A %B %d")

    def to_dict(self):
        """将日程表转换为字典格式，用于序列化
        
        Returns:
            表示日程表的字典
        """
        return {
            "create": (
                self.create.strftime("%Y%m%d-%H:%M:%S") if self.create else None
            ),
            "daily_schedule": self.daily_schedule,
        }
