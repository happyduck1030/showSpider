import pymongo

c = pymongo.MongoClient('mongodb://localhost:27017')
db = c['sentiment_monitor']

print('监控任务:')
docs = list(db.monitors.find({}))
for d in docs:
    print(f"ID: {d['_id']}, keyword: {d.get('keyword')}, sources: {d.get('sources')}")

print()
print('数据统计:')
print(f"总数据: {db.posts.count_documents({})}")
print(f"豆瓣数据: {db.posts.count_documents({'source': 'douban'})}")
print(f"微博数据: {db.posts.count_documents({'source': 'weibo'})}")