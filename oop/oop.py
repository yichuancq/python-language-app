import os
import math
import Tools

class Person:

    def __init__(self):  
        self.sex=''
        self.age=0
        self.name=''
        self.show_person_info()  #调用函数

    def show_person_info(self):
        print('call person info>>>')
       # print(f'person info {self.age}')

# 子类继承父类
class Student(Person):
    def __init__(self, student_id, major, grade=0,age=0):
        # 调用父类的构造函数初始化通用属性
        super().__init__()
        
        # 初始化学生特有的属性
        self.student_id = student_id  # 学号
        self.major = major            # 专业
        self.grade = grade            # 年级
        self.courses = []             # 所选课程列表
        self.age=age

        self.show_info()
        
    def enroll_course(self, course_name):
        """选课方法"""
        if course_name not in self.courses:
            self.courses.append(course_name)
            print(f"{self.name}已成功选修《{course_name}》")
        else:
            print(f"{self.name}已选修《{course_name}》")
            
    def get_courses(self):
        """获取所选课程列表"""
        return self.courses
    
    def show_info(self):
        """重写父类的信息展示方法"""
        # 调用父类的方法展示基本信息
        # super().show_info()
        # 展示学生特有的信息
        print(f"学生信息: 学号={self.student_id}, 专业={self.major}, 年级={self.grade}")
        print(f"学生信息: age={self.age}")


if __name__ == "__main__":
    # 创建一个Student实例
    stu = Student(student_id="2023001", major="计算机科学", grade=2,age=20)
    
    # 调用继承的方法
    stu.enroll_course("Python编程")
    stu.enroll_course("数据结构")
    # stu.show_info
    
    # 显示所有课程
    print(f"{stu.name}的课程: {stu.get_courses()}")    