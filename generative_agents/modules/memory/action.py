"""generative_agents.memory.action"""

import datetime

from modules import utils
from .event import Event


class Action:
    """智能体行动类
    
    表示智能体在虚拟世界中执行的具体行动，包含事件、时间和持续时间等信息。
    """
    
    def __init__(
        self,
        event,        # 行动的主要事件
        obj_event=None,  # 与物体交互的事件（可选）
        start=None,    # 行动开始时间
        duration=0,    # 行动持续时间（分钟）
    ):
        """初始化行动实例
        
        Args:
            event: 描述行动的事件对象
            obj_event: 与物体交互相关的事件对象（可选）
            start: 行动开始时间，如果为None则使用当前时间
            duration: 行动持续时间（分钟）
        """
        self.event = event
        self.obj_event = obj_event
        self.start = start or utils.get_timer().get_date()  # 如果未提供开始时间，则使用当前时间
        self.duration = duration
        self.end = self.start + datetime.timedelta(minutes=self.duration)  # 计算结束时间

    def abstract(self):
        """生成行动的摘要信息
        
        Returns:
            包含行动状态、事件和物体事件（如果有）的字典
        """
        status = "{} [{}~{}]".format(
            "已完成" if self.finished() else "进行中",
            self.start.strftime("%Y%m%d-%H:%M"),
            self.end.strftime("%Y%m%d-%H:%M"),
        )
        info = {"status": status, "event": str(self.event)}
        if self.obj_event:
            info["object"] = str(self.obj_event)
        return info

    def __str__(self):
        """返回行动的字符串表示
        
        Returns:
            格式化后的行动摘要信息
        """
        return utils.dump_dict(self.abstract())

    def finished(self):
        """判断行动是否已完成
        
        根据行动的持续时间、事件地址和当前时间判断行动是否已完成
        
        Returns:
            布尔值，表示行动是否已完成
        """
        if not self.duration:
            return True  # 如果没有持续时间，则认为已完成
        if not self.event.address:
            return True  # 如果事件没有地址，则认为已完成
        return utils.get_timer().get_date() > self.end  # 如果当前时间超过结束时间，则已完成

    def to_dict(self):
        """将行动转换为字典格式，用于序列化
        
        Returns:
            表示行动的字典，包含事件、物体事件、开始时间和持续时间
        """
        return {
            "event": self.event.to_dict(),
            "obj_event": self.obj_event.to_dict() if self.obj_event else None,
            "start": self.start.strftime("%Y%m%d-%H:%M:%S"),
            "duration": self.duration,
        }

    @classmethod
    def from_dict(cls, config):
        """从字典创建行动实例
        
        Args:
            config: 包含行动信息的字典
            
        Returns:
            新创建的Action实例
        """
        config["event"] = Event.from_dict(config["event"])
        if config.get("obj_event"):
            config["obj_event"] = Event.from_dict(config["obj_event"])
        config["start"] = utils.to_date(config["start"])
        return cls(**config)
