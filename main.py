from playsound import playsound
from abc import ABC, abstractmethod
import requests
import json
import datetime
import time
import random

def notify():
    playsound('notification.mp3')

class Flat:
    def __init__(self):
        self.price = None
        self.address = None
        self.url = None
        self.metro = None

    def __str__(self):
        return f'{self.price}$ {self.address} {self.metro} {self.url}'
    
    def __eq__(self, value):
        return self.url == value.url
    
    def __hash__(self):
        return self.url.__hash__()

class Provider(ABC):
    @abstractmethod
    def getPrice(json):
        pass

    @abstractmethod
    def getAddress(json):
        pass

    @abstractmethod
    def getUrl(json):
        pass

    @abstractmethod
    def getMetro(json):
        pass
    
    @abstractmethod
    def getJsonArray():
        pass

class Storage(ABC):
    @abstractmethod
    def load(self):
        pass

    @abstractmethod
    def contains(self, flat) -> bool:
        pass

    @abstractmethod
    def write(self, flat):
        pass

    @abstractmethod
    def size(self):
        pass

    @abstractmethod
    def commit(self):
        pass



class JsonStorage(Storage):
    def __init__(self):
        self.filename = "flats.json"
        self.storage = []
        self.hasChanges = False

    def load(self):
        with open(self.filename, 'r') as f:
            self.storage = json.load(f)
            for i in range(len(self.storage)):
                fl = Flat()
                fl.__dict__ = self.storage[i]
                self.storage[i] = fl

    def contains(self, flat):
        return flat in self.storage

    def write(self, flat):
        self.hasChanges = True
        self.storage.append(flat)

    def commit(self):
        if not self.hasChanges:
            return 
        
        with open(self.filename, 'w') as f:
            json.dump([flat.__dict__ for flat in self.storage], f, indent=4, ensure_ascii=False)
        self.hasChanges = False

    def size(self):
        return len(self.storage)
    


class KufarProvider(Provider):
    def getJsonArray(self):
        result = requests.get('https://api.kufar.by/search-api/v2/search/rendered-paginated?cat=1010&cur=USD&gtsy=country-belarus~province-minsk~locality-minsk&lang=ru&prc=r%3A0%2C340&rms=v.or%3A2%2C1&size=30&typ=let')
        json_str = result.content.decode()
        tmp = json.loads(json_str)
        return tmp['ads']
    
    def getPrice(self, jsonDict:dict):
        return int(jsonDict['price_usd']) / 100
    
    def getMetro(self, jsonDict: dict):
        parameter = next((x for x in jsonDict['ad_parameters'] if x["pl"] == 'Метро' or x["p"] == 'metro'), None)
        if parameter != None:
            return parameter['vl'][0]
        return None
    
    def getUrl(self, jsonDict: dict):
        return jsonDict['ad_link']
    
    def getAddress(self, jsonDict: dict):
        parameter = next((x for x in jsonDict['account_parameters'] if x["pl"] == 'Адрес' or x["p"] == 'address'), None)
        return parameter['v']
    
    def __str__(self):
        return 'KufarProvider'


class OnlinerProvider(Provider):
    def getJsonArray(self):
        response = requests.get('https://r.onliner.by/sdapi/ak.api/search/apartments?only_owner=true&price%5Bmin%5D=50&price%5Bmax%5D=320&currency=usd&rent_type%5B%5D=1_room&rent_type%5B%5D=2_rooms&rent_type%5B%5D=3_rooms&rent_type%5B%5D=4_rooms&rent_type%5B%5D=5_rooms&rent_type%5B%5D=6_rooms&bounds%5Blb%5D%5Blat%5D=53.753582905249914&bounds%5Blb%5D%5Blong%5D=27.30789184570313&bounds%5Brt%5D%5Blat%5D=54.042860611817765&bounds%5Brt%5D%5Blong%5D=27.81600952148438&page=1&v=0.21458394052164453')
        res = response.content.decode()

        return json.loads(res)['apartments']
    
    def getAddress(self, json):
        return json['location']['address']
    
    def getMetro(self, json):
        return None
    
    def getPrice(self, json):
        return json['price']['converted']['USD']['amount']
    
    def getUrl(self, json):
        return json['url']
    
    def __str__(self):
        return 'OnlinerProvider'

def getData(provider: Provider):
    jsonFlats = provider.getJsonArray()
    flats = []
    for json in jsonFlats:
        flat = Flat()
        flat.price = provider.getPrice(json)
        flat.address = provider.getAddress(json)
        flat.url = provider.getUrl(json)
        flat.metro = provider.getMetro(json)

        flats.append(flat)

    return flats

FROM = 30
TO = 90

def log(provider: Provider, diff: list[Flat], previous: list[Flat], res: list[Flat]):
    with open("log.txt", 'a') as file:
        try:

            timeStr = datetime.datetime.now().strftime('%B-%d %H:%M:%S')
            print(f'{timeStr} {provider} diff: {len(diff)} previous: {len(previous)} res {len(res)}', file=file)

            print('res:', file=file)
            for r in res:
                print(u''.join(str(r)), file=file)

            print("Previous", file=file)
            for p in previous:
                print(u''.join(str(p)), file=file)

            print("Diff", file=file)
            for d in diff:
                print(u''.join(str(d)), file=file)

            print('-------------------', file=file)
        except:
            pass
        finally:
            pass


storage = JsonStorage()
provs = [KufarProvider(), OnlinerProvider()]

storage.load()
print(f'size of storage: {storage.size()}')

print(datetime.datetime.now().strftime('%B-%d %H:%M:%S'))
while True:
    hasNew = False
    for prov in provs:
        res = getData(prov)
        diff = [r for r in res if not storage.contains(r)]

        if len(diff) != 0:
            if hasNew == False:
                print('-----------------')
                print(datetime.datetime.now().strftime('%B-%d %H:%M:%S'))

            print(prov)

            for d in diff:
                print(d)
                storage.write(d)

            hasNew = True

    storage.commit()
    if hasNew:
        notify()

    time.sleep(FROM + random.random() * (TO - FROM))


