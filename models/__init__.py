from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
 
# 导入所有模型以确保它们被注册
from .innovation import InnovationStats, ProjectField, Achievement, InnovationCarousel
from .team_leader import TeamLeader
from .team_member import TeamMember
from .research_project import ResearchProject
from .innovation_project import InnovationProject
from .analytics import VisitRecord, SiteStatistics, ProgramRunRecord, GlobalStatistics 