from urllib.parse import urlencode
from collections import OrderedDict

from scrapy import Request, Spider


def read_proxy_key(file_name):
    with open(file_name, 'r') as file:
        return ''.join([line.strip() for line in file if line.strip()])

class AsinSpider(Spider):
    name = "amazon"
    start_link = "https://www.amazon.ae/"

    custom_settings = {
        'CONCURRENT_REQUESTS': 1,

        'FEEDS': {
            'output/Amazon Sold Item.csv': {
                'format': 'csv',
                'overwrite': True
            }
        },

        'SCRAPEOPS_API_KEY' : read_proxy_key('input/proxy_key.text'),
        'SCRAPEOPS_PROXY_ENABLED' : True,
        'SCRAPEOPS_PROXY_SETTINGS' : {'country': 'us'},
        'DOWNLOADER_MIDDLEWARES' : {
            'scrapeops_scrapy_proxy_sdk.scrapeops_scrapy_proxy_sdk.ScrapeOpsScrapyProxySdk': 725,
        }
    }

    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'en-GB,en;q=0.9',
        'device-memory': '8',
        'downlink': '10',
        'dpr': '2',
        'ect': '4g',
        'priority': 'u=0, i',
        'rtt': '100',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
        'viewport-width': '1280',
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.asin_list = self.read_csv()

    def start_requests(self):
        yield Request(url=self.start_link, callback=self.parse, headers=self.headers)

    def parse(self, response, **kwargs):
        for asin in self.asin_list:
            product_url = f"https://www.amazon.ae/dp/{asin}"
            yield Request(url=product_url, callback=self.parse_product,headers=self.headers,
                          meta={'asin': asin, 'product_url': product_url})

    def parse_product(self,response):
        asin = response.meta.get('asin')
        sold = response.css('#social-proofing-faceout-title-tk_bought span.a-text-bold::text').re_first(r'[0-9+]+')

        if not sold:
            """If the 'sold' value is not found on the detail page, request it from the listing page instead"""

            query_string = urlencode({'k': asin})
            url = f"https://www.amazon.ae/s?{query_string}"
            yield Request(url, headers=self.headers, callback=self.parse_listing, meta={'asin': asin})

        else:
            item = OrderedDict()

            item['Asin'] = asin
            item['Sold unit'] = sold
            item['Product url'] = response.url

            yield item

    def parse_listing(self,response):
        """From the listing page, retrieve the 'sold' value of the same product by using a matching check """

        url = response.css('div[data-cy="reviews-block"] a[class*="a-link-normal"]::attr(href)').get('')
        asin = response.meta.get('asin')

        if asin in url:
            item = OrderedDict()

            item['Asin'] = asin
            item['Sold unit'] = response.css('div[data-cy="reviews-block"] span.a-size-base.a-color-secondary::text').re_first(r'[0-9+]+')
            item['Product url'] = response.url

            yield item

    def read_csv(self):
        with open('input/ASINs.text', 'r') as file_name:
            return [line.strip() for line in file_name if line.strip()]
