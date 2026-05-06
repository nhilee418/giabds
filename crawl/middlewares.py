from scrapy import signals
import random

from itemadapter import is_item, ItemAdapter

class BatdongsanSpiderMiddleware:
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    #gọi ngay trước mỗi response vào hàm parse trong spider
    def process_spider_input(self, response, spider):
        return None

    #xử lý thông tin spider lấy được gồm items đã lấy và requests mới
    def process_spider_output(self, response, result, spider):
        for i in result:
            yield i

    #gọi nếu process_spider_input throw exception (lỗi)
    def process_spider_exception(self, response, exception, spider):
        pass

    #chạy lần đầu khi khởi động spider
    def process_start_requests(self, start_requests, spider):
        for r in start_requests:
            yield r

    def spider_opened(self, spider):
        spider.logger.info("Spider opened: %s" % spider.name)


class BatdongsanDownloaderMiddleware:
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    def process_request(self, request, spider):
        return None

    #kiểm tra nếu lỗi web
    def process_response(self, request, response, spider):
        return response

    def process_exception(self, request, exception, spider):
        pass
    
    #ghi log spider đã mở gì
    def spider_opened(self, spider):
        spider.logger.info("Spider opened: %s" % spider.name)

class UARotatorMiddleware:
    def __init__(self, user_agents):
        self.user_agents = user_agents

    @classmethod
    #sử dụng các agent khác nhau
    def from_crawler(cls, crawler):
        user_agents = crawler.settings.get('USER_AGENTS', [])
        return cls(user_agents)

    #request bằng các agent ngẫu nhiên
    def process_request(self, request, spider):
        user_agent = random.choice(self.user_agents)
        request.headers['User-Agent'] = user_agent