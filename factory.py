def activity_summary(counts, batch_size):
    total = 0
    for count in counts:
        total += count

    if counts: 
        average = total / len(counts) 

    else: 
        average = 0.0
    return {
        'total': total,
        'average': average,
        'full_batches': total // batch_size,
        'remaining': total % batch_size
    }


def low_stock(stock, threshold):
    low_items = []
    for item, quantity in stock.items():
        if quantity < threshold:
            low_items.append(item)
    low_items.sort()
    return low_items


class Robot:
    def __init__(self, name):
        self.name = name
        self.active = False

    def start(self):
        self.active = True
        return None

    def stop(self):
        self.active = False
        return None

    def description(self):
        return f"Device: {self.name}"


class AssemblyRobot(Robot):
    def __init__(self, name, capacity):
        super().__init__(name)
        self.capacity = capacity

    def description(self):  
        return f"{super().description()} | Capacity: {self.capacity}"

    def can_process(self, quantity):
        return bool(self.active and quantity > 0 and quantity <= self.capacity)


class TemperatureSensor:
    def __init__(self, reading, limit):
        self.reading = reading
        self.limit = limit

    def update(self, reading):
        self.reading = reading
        return None

    def is_safe(self):
        return bool(self.reading < self.limit)


class Factory:
    def __init__(self, worker, sensor, stock, prices):
        self.worker = worker
        self.sensor = sensor
        self.stock = stock.copy()
        self.prices = prices.copy()
        self.queue = []
        self.history = []
        self.next_id = 1

    def restock(self, item, quantity):
        if quantity <= 0:
            return False
        self.stock.update({item: self.stock.get(item, 0) + quantity})
        return True

    def submit_request(self, item, quantity):
        if item not in self.stock or item not in self.prices:
            return 'Unknown item'
        if quantity <= 0:
            return 'Invalid quantity'
        self.queue.append({'item': item, 'quantity': quantity})
        return 'Queued'

    def process_next(self):
        if not self.queue:
            return 'Queue empty'
        request = self.queue[0]
        item = request['item']
        quantity = request['quantity']
        if not self.worker.can_process(quantity):
            return 'Worker unavailable'
        elif not self.sensor.is_safe():
            return 'Unsafe reading'
        elif self.stock[item] < quantity:
            return 'Insufficient stock'
        else:
            self.stock[item] -= quantity
            self.queue.pop(0)
            self.history.append({
                'id': self.next_id,
                'item': item,
                'quantity': quantity,
                'cost': quantity * self.prices[item],
                'returned': False
            })
            self.next_id += 1
            return 'Processed'

    def process_many(self, limit):
        if limit <= 0:
            return 0
        processed_count = 0
        while processed_count < limit:
            if not self.queue:
                break
            result = self.process_next()
            if result == 'Processed':
                processed_count += 1
            else:
                break
        return processed_count

    def return_request(self, request_id):
        for record in self.history:
            if record['id'] == request_id:
                if not record['returned']:
                    self.stock[record['item']] += record['quantity']
                    record['returned'] = True
                    return True
                return False
        return False

    def stock_report(self):
        return sorted(self.stock.items())

    def totals(self):
        active_quantity = 0
        active_cost = 0
        for record in self.history:
            if not record['returned']:
                active_quantity += record['quantity']
                active_cost += record['cost']
        average_cost = (active_cost / active_quantity) if active_quantity > 0 else 0.0
        return {
            'quantity': active_quantity,
            'cost': active_cost,
            'average_cost': average_cost,
            'pending': len(self.queue)
        }


def handle_command(system, command):
    match command:
        case 'start':
            system.worker.start()
            return 'Started'
        case 'stop':
            system.worker.stop()
            return 'Stopped'
        case 'next':
            return system.process_next()
        case 'report':
            return system.stock_report()
        case 'totals':
            return system.totals()
        case _:
            return 'Invalid command'