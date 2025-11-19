"""generative_agents.memory.event"""


class Event:
    """事件类
    
    表示虚拟世界中发生的事件，采用主谓宾结构描述，包含地址和表情等信息。
    """
    
    def __init__(
        self,
        subject,         # 事件主体
        predicate=None,  # 事件谓语
        object=None,     # 事件客体
        address=None,    # 事件发生地址
        describe=None,   # 事件描述
        emoji=None,      # 事件关联表情
    ):
        """初始化事件实例
        
        Args:
            subject: 事件的主体
            predicate: 事件的谓语，默认为"此时"
            object: 事件的客体，默认为"空闲"
            address: 事件发生的地址，默认为空列表
            describe: 事件的描述，默认为空字符串
            emoji: 事件相关的表情，默认为空字符串
        """
        self.subject = subject
        # self.predicate = predicate or "is"
        # self.object = object or "idle"
        self.predicate = predicate or "此时"
        self.object = object or "空闲"
        self._describe = describe or ""
        self.address = address or []
        self.emoji = emoji or ""

    def __str__(self):
        """返回事件的字符串表示
        
        Returns:
            格式化后的事件描述
        """
        if self._describe:
            des = "{}".format(self._describe)
        else:
            des = "{} {} {}".format(self.subject, self.predicate, self.object)
        # if self.emoji:
        #     des += "[{}]".format(self.emoji)
        if self.address:
            des += " @ " + ":".join(self.address)
        return des

    def __hash__(self):
        """生成事件的哈希值
        
        用于在集合或字典中作为键值使用
        
        Returns:
            事件的哈希值
        """
        return hash(
            (
                self.subject,
                self.predicate,
                self.object,
                self._describe,
                ":".join(self.address),
            )
        )

    def __eq__(self, other):
        """判断两个事件是否相等
        
        通过比较哈希值确定两个事件是否相同
        
        Args:
            other: 要比较的另一个对象
            
        Returns:
            布尔值，表示两个事件是否相等
        """
        if isinstance(other, Event):
            return hash(self) == hash(other)
        return False

    def update(self, predicate=None, object=None, describe=None):
        """更新事件的谓语、客体或描述
        
        Args:
            predicate: 新的谓语，默认为"此时"
            object: 新的客体，默认为"空闲"
            describe: 新的描述，如果为None则保持原有描述
        """
        # self.predicate = predicate or "is"
        # self.object = object or "idle"
        self.predicate = predicate or "此时"
        self.object = object or "空闲"
        self._describe = describe or self._describe

    def to_id(self):
        """生成事件的唯一标识
        
        Returns:
            包含主体、谓语、客体和描述的元组
        """
        return self.subject, self.predicate, self.object, self._describe

    def fit(self, subject=None, predicate=None, object=None):
        """检查事件是否符合指定的主体、谓语和客体
        
        Args:
            subject: 要匹配的主体，如果为None则不检查
            predicate: 要匹配的谓语，如果为None则不检查
            object: 要匹配的客体，如果为None则不检查
            
        Returns:
            布尔值，表示事件是否符合指定条件
        """
        if subject and self.subject != subject:
            return False
        if predicate and self.predicate != predicate:
            return False
        if object and self.object != object:
            return False
        return True

    def to_dict(self):
        """将事件转换为字典格式，用于序列化
        
        Returns:
            表示事件的字典
        """
        return {
            "subject": self.subject,
            "predicate": self.predicate,
            "object": self.object,
            "describe": self._describe,
            "address": self.address,
            "emoji": self.emoji,
        }

    def get_describe(self, with_subject=True):
        """获取事件的描述文本
        
        Args:
            with_subject: 是否在描述中包含主体
            
        Returns:
            事件的描述文本
        """
        describe = self._describe or "{} {}".format(self.predicate, self.object)
        subject = ""
        if with_subject:
            if self.subject not in describe:
                subject = self.subject + " "
        else:
            if describe.startswith(self.subject + " "):
                describe = describe[len(self.subject) + 1:]
        return "{}{}".format(subject, describe)

    @classmethod
    def from_dict(cls, config):
        """从字典创建事件实例
        
        Args:
            config: 包含事件信息的字典
            
        Returns:
            新创建的Event实例
        """
        return cls(**config)

    @classmethod
    def from_list(cls, event):
        """从列表创建事件实例
        
        Args:
            event: 包含事件信息的列表
            
        Returns:
            新创建的Event实例
        """
        if len(event) == 3:
            return cls(event[0], event[1], event[2])
        return cls(event[0], event[1], event[2], event[3])
