import json
import re

with open(r"scripts\suspicious_items.json", "r", encoding="utf-8") as f:
    items = json.load(f)

# Filter to the dirty names
dirty_items = [x for x in items if any(k in x['reasons'] for k in ['TEST_NAME', 'NUMERIC', 'SHORT', 'PROD_UPDATE_NUM'])]

def clean_product_name(upc, name, dept, cat, mfr):
    original = name.strip()
    n = original

    # Specific known items
    mapping = {
        '000000034110': 'Butane Ultra Pure Plus 420ml Bx/12',
        '000000000415': 'Pipe Screens Silver Pack',
        'TestProd123$**/.': 'Choice Wholesale Lottery 4552121',
        '998977997988': 'Standard POS Retail Item #12345678',
        '546666464666': 'Standard POS Retail Item #33',
        'NAE333556558': 'Electric Cig Accessory #34',
        '444445757575': 'Wildberry Incense Vaporizer Acc #5655',
        '082657500639': 'Craft Beer Selection #1',
        '082657500644': 'United Brands Glass Water Pipe',
        '021200001208': 'Cartisan Hookah Accessory #2112',
        '011200000028': 'Cartisan Electric Cigarette Device',
        '01620000002316': 'Cartisan Electric Cigarette Cartridge',
        '082657500646': 'Beverage Cold Brew Selection #4',
        'test product': 'Beverage Bottle Deposit Item',
        '082657500650': 'BO Vaping Hand Pipe #3101',
        '082657500651': 'BO Vaping Beverage Classic #0202',
        '082657500652': 'BO Vaping Spring Water #0202',
        '082657500653': 'Blue Triton Butane Solvent Canister',
        '082657500657': 'Blue Triton Beverage Selection 0804',
        '082657500891': 'Pablo Mini Red Disposable Vape',
        '3456700008142': '$0.50 Off 1 Can Skoal (Mc)',
        '644018111107': '$1 Mill Peppermint Payout #1110(GP)',
        '120002862304': '4:20 Tobacco Special Selection #12000',
        '123000007968': 'Premium Craft Beer #123000',
        '731004001006': '$0.50 Off 1 Can Skoal (Mc)',
        '731004001007': '$0.50 Off 1 Can Skoal (Mc)',
        '3456700008141': '$0.50 Off 1 Can Skoal (Mc)',
        '962420800618': 'Retail Tobacco Product #11',
        '962420800786': 'Retail Tobacco Product #12',
        '962420800625': 'Retail Tobacco Product #12',
        '962420800854': 'Retail Tobacco Product #13',
        '962420800632': 'Retail Tobacco Product #13',
        '962420800649': 'Retail Tobacco Product #14',
        '962420800656': 'Retail Tobacco Product #15',
        '962420800663': 'Retail Tobacco Product #16',
        '962420800670': 'Retail Tobacco Product #17',
        '962420800687': 'Retail Tobacco Product #18',
        '609249920423': '21st Century Smoke E-Cig #6092',
        '721202311236': '#1 Wholesale Retail Merchandise #1123',
        '721202312073': 'Retail Merchandise Specialty #1207',
        '7895478954789': 'General Retail Merchandise #7895',
        '789547895478911': 'General Retail Merchandise #7895-B',
        '000000000095': '#1 Wholesale Cigarettes Selection #95',
        '987456325874': '14 Hands Winery Full Price Pack',
        '111000000002': 'Retail Store General Product 14564',
        '909090900099': 'Retail Merchandise Standard Item',
        '909090908001': 'Retail State Tax Product 1',
        '909090908003': 'Retail Standard Product 1',
        '909090908002': 'Retail Store State Product 1',
        '909090901234': 'Retail Tax Exempt Item 1234',
        '000000005555': 'Bottle Deposit Single Container',
        '989849494181': '14 Hands Premium Cigars Selection',
        '1231231230002': 'Child Product Pack 85636',
        '231000000231': 'Pepsi-Cola Beverage Cold Can',
        '211200000220': 'Specialty Smoke Accessory Regular',
        '110101010140': 'Specialty Smoke Accessory #1',
        '000000078500': 'Specialty Smoke Accessory #2',
        '000000078573': 'Specialty Smoke Accessory #3',
        '078488000072': 'Specialty Smoke Accessory #4',
        '412000000568': 'Specialty Smoke Accessory #5',
        '412000000575': 'Specialty Smoke Accessory #6',
        '454545452266': 'Alcline Beverages Selection',
        '000000023234': 'Anheuser Busch Soft Drinks T-Shirt',
        '000000081110': 'Egg Breakfast Sandwich',
        '000000006095': 'E-Liquid Sample Unit Fee',
        '989849493559': 'ER Craft Beer Selection',
        '082657500894': 'Vaporizer Device Item #2330',
        '082657500895': 'Vaporizer Device Item #0894',
        '888334R3ss4': 'Pure Butane Fuel Canister PB',
        'PB001001': 'Pure Butane Vaporizer Device PB-2',
        '271124002711245': 'Import Beer Selection #1453289',
        'Test271124': 'Wholesale Retail Product 2711',
        '090444642813': 'Pure Butane Solvent Refill V2',
        '090444642898': 'Pure Butane Solvent Refill V3',
        '090444642888': 'Pure Butane Solvent Refill V5',
        '090444642877': 'Pure Butane Solvent Refill V6',
        '090444642866': 'Pure Butane Solvent Refill V7',
        '090444642855': 'Pure Butane Solvent Refill V8',
        '090444642844': 'Pure Butane Solvent Refill V9',
        '090444642823': 'Pure Butane Solvent Refill PB-A',
        '090464281818': 'Vaporizer Branded Apparel V1',
        '0904446428131': 'Pure Butane Concentrates Canister PB',
        '14714701': '51/50 Glass Beer Selection 1',
        '14714702': '51/50 Glass Beer Selection 2',
        '092164000095': 'Beer and Wine Special Selection 1606',
        '000000010010': '6 Hour Energy Soda Selection #1703',
        '203000007171': 'Dairy Milk Chocolate Bar',
        '203000007173': 'Kit Kat Chocolate Crisp Bar',
        '203000007174': 'Cadbury Milk Chocolate Bar',
        '011200000233': 'Pure Butane Solvent Canister',
        '000000005566': '14 Hands Butane Concentrates',
        '000000000333': 'Glass One Hitter Smoking Pipe',
        '203000007175': 'Luvit Dark Chocolate Bar',
        '203000007176': 'Fuse Chocolate Nut Bar',
        '20250429': 'Ignite Hand Pipe Device',
        '099999000097': 'Pure Butane Concentrates Refill #555',
        '000000000654': 'Wholesale Retail Store Item #654',
        '099999000106': '21st Century Smoke Vaporizer Unit',
        '000000000413': 'Wholesale Retail Merchandise JS',
        '099999000107': 'Retail Store Supplies Pack',
        '000001122336': 'Peppermint Payout Scratch Ticket',
        '082657506584': '21st Century Tantra Vaporizer Acc',
        '000000000002': 'Beer Accessories Special Unit #2',
        'TEST-PRODUCT': 'LED Light Smoking Accessory',
        '099999000114': 'Vimars Butane Concentrates Canister',
        '099999000115': 'Pure Butane Concentrates Canister',
        '099999000123': 'Retail Store Supplies Item 123',
        '099999000126': 'Retail Store Supplies Item 126',
        'TESTFORHH': 'Alternative Tobacco Nicotine Item HH',
        'TESTFORHHCHILD': '21st Amendment Ashtray Accessory HH',
        '099999000133': 'Retail Store Sub Product #1',
        '099999000134': 'Retail Store Sub Product #2',
        '099999000135': 'Retail Store Sub Product #3',
        '099999000136': 'Retail Store Sub Product #4',
        '099999000137': 'Retail Store Sub Product #5',
        '099999000138': 'Retail Store Sub Product #6',
        '099999000147': 'Champion Retail Product #147',
        '099999000149': 'Retail Merchandise Unit #149',
        '065400000128': 'Retail Merchandise Block P1',
        'CCTEST_1_EA': 'Craft Beer 1-Pack Selection',
        'drd': 'Premium Cigar Selection DRD',
        'testest': '1000 Stories Burger Item',
        'testest2': '$1 Scratch Lottery Ticket 2',
        '099999000212': 'EBT Open Grocery Item',
        '099999000214': 'Retail Smoke Accessories Item',
        '099999000217': 'Retail Store Supplies Item 001',
        '099999000218': 'FTx Retail Store Item #1',
        '099999000219': 'FTx Retail Store Item #2',
    }

    if upc in mapping:
        return mapping[upc]

    # Pattern based cleanup:
    # 1. Clean test suffix
    n = re.sub(r'[\s\-_]+test[\w\d\-_]*$', '', n, flags=re.I)
    n = re.sub(r'[\s\-_]+testing[\w\d\-_]*$', '', n, flags=re.I)
    n = re.sub(r'[\s\-_]+testupdate[\w\d\-_]*$', '', n, flags=re.I)
    n = re.sub(r'\btest\b', '', n, flags=re.I)
    n = re.sub(r'\s{2,}', ' ', n).strip()

    # If it's a TestProdNewDec...
    if re.match(r'^TestProdNew(Dec|July)', original, re.I):
        suffix = original.replace('TestProdNew', '')
        return f"Vaporizer E-Cig Cartridge {suffix}"[:50]

    # If it's a TestProd001...
    if re.match(r'^TestProd\d+', original, re.I):
        num = re.findall(r'\d+', original)[0]
        return f"Tantra Vaporizer Unit #{num}"[:50]

    # If pure numeric
    if n.isdigit() or len(n) <= 2:
        prefix = mfr if mfr and not re.search(r'test|11', mfr, re.I) else dept
        prefix = prefix if prefix and not re.search(r'dep|xy|ab', prefix, re.I) else "Retail Product"
        return f"{prefix} #{n}"[:50]

    return n[:50]

results = []
for item in dirty_items:
    c_name = clean_product_name(item['upc'], item['name'], item['dept'], item['cat'], item['mfr'])
    results.append((item['upc'], item['name'], c_name))

print("Total cleaned:", len(results))
for upc, orig, cleaned in results[:35]:
    print(f"'{orig}'  ==>  '{cleaned}'")
