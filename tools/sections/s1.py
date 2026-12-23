"""Section 1, West End and Camden: landmarks corrected or added by hand."""
import math

PICK = {
    'Centre Point Tower': {'color': 9, 'height': 117, 'parts': False},
    'British Museum': {'color': 1},
    'St Pancras Renaissance London Hotel': {'color': 10, 'height': 27},
    'Madame Tussauds': {'color': 1, 'height': 16, 'parts': False},
    'Senate House': {'color': 1, 'height': 20, 'parts': False},
    'British Library': {'color': 10, 'height': 24},
    'Roundhouse': {'color': 0, 'height': 9, 'parts': False},
    'London Central Mosque': {'color': 9, 'height': 10},
    'London Paddington Railway Station': {'color': 0, 'height': 7, 'parts': False},
    'e4024000-21e9-4920-ac2d-767c6cb60fdd': {'color': 5, 'height': 90, 'parts': False},
    'a0522042-7936-4c38-8523-883efe042e67': {'color': 5, 'height': 98},
    'All Souls Church': {'color': 1, 'height': 13},
    "Lord's Pavilion": {'color': 10, 'height': 17},
    'Mound Stand': {'color': 0, 'height': 14}, 'Tavern Stand': {'color': 9, 'height': 14}, 'Allen Stand': {'color': 9, 'height': 11}, 'Grand Stand': {'color': 9, 'height': 19},
    'Edrich Stand': {'color': 9, 'height': 15}, 'Compton Stand': {'color': 9, 'height': 15}, 'Warner Stand': {'color': 9, 'height': 16},
}
SKIP = ['BT Tower', "Lord's Media Centre", 'St Pancras International Station', 'Gasholder Apartments', '7f7178fd-2710-4d11-9178-75c1d16e31bc'] + '''
cce26002-f047-3322-866c-85c3a52b5e2c 5a13d352-c87f-3d6a-8d91-b65f208a390a 6cb41717-f9fa-380b-a09a-a2d4477d109d 5131d58a-74fd-35be-b977-d893bc0c4c35 06b07e30-339f-3daa-9d7b-4e4c8ef215ce
835da88c-b27d-37e2-b04f-ac38b0447854 1580f655-b31e-3e06-b87a-09733cb8610e 3a895144-32bc-3a0d-83ec-abbe84e93ac0 9ae3021e-6cc2-38bb-812c-1247dfaa22f6 605f10ee-913e-381d-b661-09435ae1f69f
708b4bc7-fdc0-3f6f-9596-81707d4df0a7 c037d9af-1790-357d-b07e-4a59ba986411 c2e001fc-6995-3d73-882c-984a46f44d5e 98724373-f47e-36c5-ab29-15866475700e 10aac938-35d0-3850-9282-228161026419
fc7b69c4-8cf6-39de-838d-e347eac0c993 bb5600f6-0e05-3ea7-a09e-aad79967389d 0a258880-4330-3a5d-9bca-bc6f48b77532 fa8f7424-5fa9-326a-90af-be965c9ac372 cd9b16ee-c9d4-3bfa-9c61-2fcc786f9dc9
84b2538d-cfb7-33af-bf53-40effdbf2e51 2c390fff-c5fc-3b82-9f59-f325f9600bab 3a7fb6dd-2bd1-30e9-9e86-1774137337e1 f50b8245-5317-3351-b552-424e87c87604 5c0b4ae5-2394-3ae6-857f-581393acdeb9
b7357f0e-0f5d-3857-b94a-c4e2a3093c6e 92a5dde7-43c4-30da-97cb-b5e8e52f6c6e f8069b3f-57e6-3a48-89f5-45050a03f55d eaa708ea-a62f-3cf9-bf28-65df4ca8f7c5 78fa84ee-3263-3fac-95be-e0a9079386b0
4b26226e-5936-3634-84f9-cefb14ea594d a80f31fe-1695-3ecb-9ca3-5f9f9c5c9dd3 76cb3195-92e8-30a7-a254-75147c9e6c8b f2a31bab-cdbf-3493-b738-87e6fb8c3115 da32df2a-893b-3fdd-bc52-addaa3831512
577f9505-12c4-315e-ade2-2846a532a0ec 2c5b15a4-6d82-3ac0-9107-e71e01385782 ccef0e9e-e2e9-35c5-808e-0603803a2446 d363848e-d18a-3455-99fa-d897a755529e 746c0d71-f8dc-39c6-b99f-40f051996c0a
7fed9aab-4613-3ea1-9cd2-ea4a77a74f29 e505f310-675b-32e3-a2c9-1310a552b11c ae2d8cdd-3569-383a-88ff-2cf4241bd80c d86f15e2-8bb1-39f8-9135-b20b67763553 4a49460c-7efa-35f5-8379-6341c2bd8dcb
92642ffb-422d-3e58-8e18-c0595002a550 ae9220e4-c494-380a-8fc0-32af876aade6 8ad64c76-2a69-3c48-b659-d3ccb489fdc6 1cd8920a-439c-3ade-8901-433b3d41cbc4 c4b5fdd6-7f2a-30b5-b319-e5880ca1c756
7be05a04-aa2a-3a26-88aa-888bd721b9c5 32fa864f-ea24-3302-8404-89603dfa4210 07d0949e-54cb-36c4-a9c1-8f6bc0997f73 38591b8d-c453-3c26-9745-feaae7f6d105 fb248ce3-a6c5-3eff-a847-2ffa344efdda
c733601e-fd85-3c18-8ead-3ad21b1e2436 4e7d9889-157d-394c-bf80-42b166a1d435 2cfd0c5e-ad03-3932-b8b2-7e563f5913e5 a0443eed-0767-3889-b25f-64ec6c87e964 347b6ba9-7899-39f3-b28f-99d59ad36f5d
42e07046-5b52-3ecb-91fb-b3e156b0fd53 4967d7b5-1500-31c4-9173-a769ab0bb252 c065f2b6-b4bf-3b1a-82a5-482928b71f3f 54cca2af-da47-39c7-a741-5cc40258226c 2bc17681-3dd8-3578-9b54-60febeca9b06
da57a82c-5f52-3a4f-beef-2dbb8e7f4246 6801a8f5-4dc3-35c6-b067-2155bda77c27 ba2e1c70-777a-3595-9e8c-cced31a99363 936e47f5-7587-39c8-a5f3-038b794ee437 6165251a-f80e-3bca-a322-9551c74ed085
9ded2efc-f79b-333e-84a7-37516ce13782 7752baf1-5635-37d6-9860-7327aa272f38 14cec5ec-63fc-319d-a992-1022a11f3fbd 1834dcba-5921-3d31-9a0b-ed60ba88d1d4 2cec5f84-23a4-3958-8e26-718399b583d7
a7ce53c9-67bb-3667-8d5d-983c0824a47c 84cda616-168f-34ef-ba87-c1a435eeb5cc 46a3dc72-5cfd-30b0-bee7-eb4a77e50827 4a776db0-8069-3b3c-a2f5-06944af385c7 eb7806b1-2374-3a88-930f-8147e8442e7c
a3a30d87-a9d5-381c-8b09-ee26c5cad2f3 1e5af788-5334-3c0f-b1e0-9a92eff722e3 bf80d9bd-862b-362f-ab6c-dd58aaf6814d 77aa4aef-94c4-34e5-82df-f2d152776995 ca76ed46-dc1e-3805-8f34-53c5ee9c7e69
660187ea-1ca6-3551-ad79-b45b9c963a46 5aa23da0-5db2-345d-82bf-71f670f296a8 8f053e91-6ca0-3065-80c5-445374805c8d b2e736fd-0065-35bf-a878-01803a7ee4b1 dbdf38fa-f93a-3719-aa8c-ec703186ab2a
0c8e6474-1836-3299-ac36-8200df3568c6 0d6470d7-7fdd-3a19-87c3-cbd45bce026e ecb80ee5-d51d-3197-89f8-b7fc9bc5ea80 e58304a4-bebb-3d03-96c8-2df5937b3b76 bc267414-156a-3508-885a-f9e059fb2db1
12f2c668-2e6a-3ea0-9a30-674513a5debb 61bf9cc2-01b1-370f-ad40-ffec75ab33b4 00e519d6-75f3-3785-a36b-ccd603c04ba6 28cd16b1-9c3f-3f74-97ba-1e1001c56a87 1698ccf0-cf64-3f10-87ec-16f4294d26a3
04b53b2c-f47e-3e83-87d1-14fc343ffc4d fb51e0f0-5d58-35d8-aae4-144791b2b3f9 71e7b38e-cf39-3b4a-8124-d2d366e724da 44a4e98f-47d1-3e68-8a9d-91e3fcfe7c46 78278483-65dd-305c-ab78-588b3ff8c49d
653a07d6-2ff5-365b-8262-74b0f96a23a1 bc88306c-0e6d-3662-9598-aeb47e0db11f a8f9f487-75b0-3858-a5ec-578d0a458a77 dc67d876-c9c6-323a-8911-da7cc170e173 1f18e73b-fdca-3a98-bf3a-a8a932f5aa7f
f834e387-9226-39e4-be28-dc80ee3395ee 25dc259f-b6e2-3899-8280-b03f339008c7 e7f789e3-48d2-3df2-a528-5582b8f6ce81 a6b4648d-e4d2-3e30-9b5f-8396d2a5d337 1d7d8538-4a0d-3923-8b54-36d288ffb812
21f7bdb5-6f3d-322b-9744-978ec8719278 e72ee6c7-30ae-3763-93cf-867636913666 1063acf8-fdc3-3586-b701-03791ccc4768 60e1ea39-7201-3997-9bfa-13f01fb4a510 a5356d1d-52d3-310e-b4a7-06a495b2a1de
c0f450bc-fe2d-3222-a4c2-7c5ed0490d60 edfaa661-ad78-36f4-a12b-f668f667bb04 138303c2-12c4-3dad-a9f6-bd290a55c416 353e75da-60bb-3b1e-8666-88084c75bea6 e351f711-f0ce-3568-a947-04627f20750f
46d68f57-cfb1-3edb-bea6-c9719fe8b0c1 860d788a-5007-3466-a62e-d16344256910 d18c3b6c-455c-3b2a-8981-ed467bd4631b 6d5afa29-2da1-3826-a880-04a46acb7ec0 03f7adc6-c3e5-3bd4-b2f5-36ed02f8f2df
e266cb01-2f87-3b26-8a8b-7fd2006c47c7 585221ca-fb45-38a1-b45d-7b04ab2bbd0d 55998d3a-bf3d-3235-8b33-3fe574051d28 0b61f46a-7b0f-36fa-bd5d-56f353485fa8 6952594a-e1ec-3410-942e-39cf6a90b717
86c7e611-edd5-34dc-8d96-f00dd5d1dd1c 75252797-90eb-3dfa-82cb-3de4da35e613 218ea5a4-d048-3538-8200-a31d62254782 6f419507-881e-370d-819b-e5c63ebedda3 0e76c985-5164-3618-a15b-ddeb21389237
c1e9e19b-be7f-3ba2-aaaa-95dc55f5ccf3 4ad951d2-8ed8-3ef4-9742-cde5068bb8bd 98c1e45f-9c64-3509-a6db-5e479d57ab84 070d0cf6-e107-3f57-b257-18398d2d2cb0 01bfe4ae-6085-310e-b2a7-4242dccbeb93
ce787257-c44c-3685-bc1c-776c82da6eab d16dac2a-62c5-38ea-9bc3-3c8c7ed4d32f b29a9e6f-4f4c-3382-a0a3-d88206d1a956 29d634c5-f266-3faf-a8f1-323e87142c19 749629b4-8dfb-35e2-8df7-cc2b1da5d290
56d7512d-f268-3b6b-8f33-0ef3a94e0e7d 193c9e92-f131-37dd-bd39-089dc3392805 6fe7337a-2a09-34da-8234-c133bcb48862 139e12e9-4863-32f4-a6a4-86d956065ae1 b3891147-ac29-3ff1-aae9-2d2fcdeced6d
86ce9d06-f41b-3f05-a91d-56ee9e5a54f2 082c36d5-6e3e-3a5c-8977-515730493f81 4e2b806c-8de5-3e6e-87b2-68b6d4c9518a 3cf1b8a8-610b-3890-9b4e-a74fa745125a 839664f7-3696-3be4-81d7-462e4dad3e7e
5baa6c6c-fe40-3d85-af0e-64ecaa37695f 5ad2874d-a0f9-3eed-9ef5-83e789c3ac54 036f3a27-66b1-35cd-8daa-111693377c54 e9d29de6-37a4-3c1d-8742-8315b4eb2515 155b487f-7dbf-3144-b415-e77a3b3d04c7
b69df7cb-2f5b-3cfb-acf4-6c2efb1661e1 9a689a46-524d-333f-8d14-7af8f5817dbc 269bca5a-0c66-36d0-ba15-e7ba7ef5044e 384284e8-2cdb-3e0f-8ae1-97eef08da7ad d6b08b75-60e4-3f62-bded-cdf5fba750b1
8705d503-3414-3e82-b1df-58a0a47f81e9 5eb69e17-4524-3557-9ffb-82f65e6cbfca a90e9d1f-7378-3241-a786-d15653f16ec6 6f971153-4dea-3265-a326-97ccb7583ef1 d9f22c47-b7ef-3b0b-9f46-454571a05c3a
a50c236c-a852-3fbd-a732-97233f55a172 911c7b52-1b61-39de-b0ea-7d24fe5f5dec 7cce2a49-aa0a-3f51-8600-dcbbd91dae1c c32f3f69-3cfc-3765-93ba-2d949f24ad15 d6afe198-0d2e-3b43-84c1-4f73b26e1b31
834dac5e-d35a-3075-827b-03f2157e7e86 a37c6a4c-e568-3700-a8fa-1becf72d79fd a6d99ac6-a511-3837-83dc-77ed14b5e7d0 fdcdc493-2ba3-3fae-8991-4407c4f6b1dc 77af7143-af65-3ec3-86d2-fad06801ad0e
4a3bd8ba-a2d2-3303-a746-1c43fbdc4c67 0957dc41-cd2b-315e-bd7a-e72943714dc9 a2f0a950-16a2-3bd6-884b-bc0c834ec686 e8316fe1-6726-328c-acd4-7dc1667576c7 f14ce79f-710d-3d4f-b9dd-dd78e9438155
7272387e-8123-3183-a066-b2c4d41b7134 eec28813-9536-3054-af9e-14ddca3fda22 051f1c80-28ad-39cf-ab3d-20bf90ceac22 1e066105-0c89-3330-80b5-a39008b4ff3f cf93e69b-d074-3df0-aeaf-fbb65447f4c3
31397653-225d-371c-9695-6dc073f8c39d b9614810-bd9b-32af-a461-857a063e2706 8d74ebe0-61ac-3861-919a-4c189bfe0a31 7d1e95e4-5953-397f-a1bf-0ef471ce934b 13aa36a1-5271-3931-b70f-78692262bf30
df11d694-f2a8-3632-9d2a-b97dc00faef4 728ccb5b-4fdf-3f43-951f-ecab7e0c8a33 f2dfa8fd-eeb4-34fd-a8f7-c96f57d8d2bb 4e5f98b9-b4e0-3ac7-9c3a-af04e62c896f 0768c00a-0a80-3070-a931-efb6124700b2
9d68c5bb-8efd-3c48-9f4b-a23b79c57003 66ad0607-b631-3bb0-827c-36fd6c6e4b64 5e1681d9-f988-39b5-985f-96174cd393bb ec9ba43b-3917-3729-923f-420005a6fe50 ee5be072-1069-39cd-9dc4-1bcbffc29154
78d693a8-ac82-30d5-9826-24700bf8a7f1 7c6bb486-b6bb-3358-b13a-6e5ab716cf5c 784c8c5a-a796-3529-b64d-9de0d785f762 52bc3aef-d303-3c81-b0a6-f2f526aa1810 e67a23ae-6359-3d68-8135-dff9a83583f9
74e06f3e-426b-3836-84bc-2f0a37cf6c5b bccf347a-a83d-3438-97e3-73d39a65f3c8 ef702e63-25ce-3a0e-bc8f-cc61c6878dfd c466c01e-db0c-31a1-9be3-5f8539187179 eaa089d8-386b-3758-94a2-db392e286450
d2fe38e1-1a8b-3499-bde8-82f7e3611bee e0379a5b-bb9e-3b17-9c65-5c44ee0b068b 5f1da883-b985-305e-a7c3-8f15cad73b9e 4eedf3b7-35ef-3601-ac9f-c59427e95a08 de60f02f-ecc5-3e7a-9ba8-2201c2617e3a
fba82847-87cf-3ae0-bb45-997f7018ffa7 907aa76e-fbe5-3e43-80ed-975ab6a4315e 807c6017-7a95-3629-a7da-09ce63ffecdf 582a1ab6-3ec7-3a23-bc71-3b963c86d137 9d79cda9-5b2a-3238-90f4-50500f6b780a
0f5da67a-8f70-3ebe-b76a-536c5e56428a ca5e2858-5860-376f-8435-294c2839fc08 44f9ab8e-9f1d-3f8b-a5a7-13c091597a79 ec05bfda-1032-3f01-ad88-a3a5c6c18b0f c47d2853-c81f-3bb5-b827-09cb6ca064ba
79b0eb7e-11b4-3221-8383-13520045136c c6f8d4e3-3593-3102-afeb-0559fc9df7ff ac115f2c-2b3b-358a-bc3c-2b37de5473ca edc7b9a4-3613-3891-a48f-23769ac3398d 987767c8-f2e4-334b-a41c-b8224b48a9e0
c006e3c2-7329-357d-aced-97154b790f25 350d0ead-d9c9-3a6f-ab68-9b38d6a08b8f 994f6829-2d3e-3143-8714-4da48f68f392 81a9225f-b080-31c3-9c17-fb5f55b29830 b37d1521-ca22-3b8e-b8de-54df4bc6548d
3d30cb95-eca1-3361-9984-04ec5c3d3505 223b2b70-81f1-3589-b9b6-72b47455a00c edaf00f3-1b9c-37ea-baf7-eef51675cdd0 6873222d-6ec7-328f-8726-b977938dc3d6 1a6ec200-c059-37a3-abda-62c56dd07249
acdf52cf-e539-3e24-af88-9de79b4c35eb a3e6fdd1-8570-36ea-87dc-34aae0737483'''.split()     # the museum's glass roof as hundreds of loose triangles: rebuilt below
RECOLOR = {'9f01926c-0b6e-388c-8398-b8e1d01705da': 7, '4329033d-c630-395e-ac17-b1601d6a8782': 3}
COLONNADE = [(-125.7, 1233.4), (-132.5, 1242.5), (-75.3, 1284.6), (-68.8, 1275.7), (-69.7, 1275.0), (-61.4, 1263.8), (-47.5, 1274.0), (-49.9, 1277.2), (-46.8, 1279.5), (-42.1, 1273.2), (-62.1, 1258.4), (-76.6, 1277.9), (-86.9, 1270.4), (-85.6, 1268.5), (-114.0, 1247.5), (-115.4, 1249.4), (-126.1, 1241.6), (-111.6, 1222.0), (-132.2, 1206.8), (-137.0, 1213.3), (-133.9, 1215.6), (-131.4, 1212.3), (-116.8, 1222.9), (-124.9, 1234.0), (-125.7, 1233.4)]        # under the museum's entablature
LABELS = [['BT Tower', -975, 1522, 195], ['British Museum', -147, 1322, 45], ['Centre Point', -331, 954, 123], ['St Pancras clock tower', -13, 2514, 90], ["Lord's", -3350, 2350, 35],
          ['Madame Tussauds', -2124, 1645, 34], ['Trellick Tower', -5602, 1649, 105], ['London Central Mosque', -2831, 2315, 50], ['Senate House', -276, 1493, 72]]


def vault(c, x, y, w, length, turn, wall, top, color, n=12):
    """arched train shed: nested boxes, so no two faces share a plane; length runs along the bearing turn"""
    for i in range(n):
        u = (i + .5) / n; c.box(x, y, length - i * .7, w * (1 - i / n), wall - 6 if i else 0, wall + (top - wall) * math.sqrt(1 - (1 - u) ** 2), color if i < n * .45 else 3, turn)


def build(c):
    # BT Tower: glazed shaft, open aerial galleries, wider head with the revolving floor, lattice mast
    x, y = -975, 1522
    c.drum(x, y, 5.2, 0, 176, 5)
    c.drum(x, y, 8.4, 20, 105, 3, n=24); c.drum(x, y, 8.9, 103, 106, 9, n=24)
    for z in (111, 117, 123, 129, 135): c.drum(x, y, 8.2, z, z + 1.2, 9, n=24)
    for i in range(6):
        a = i * math.pi / 3; c.box(x + 6.9 * math.cos(a), y + 6.9 * math.sin(a), 2.6, 2.6, 112.6 + 6 * (i % 4), 116.6 + 6 * (i % 4), 9, math.degrees(a))
    c.drum(x, y, 9.4, 140, 144, 9, n=24); c.drum(x, y, 10, 144.3, 151, 12, n=24); c.drum(x, y, 9.4, 151.3, 158, 4, n=24); c.drum(x, y, 10.2, 158.3, 161, 9, n=24); c.drum(x, y, 8.6, 161.3, 168, 3, n=24); c.drum(x, y, 9, 168.3, 170, 9, n=24)
    c.drum(x, y, 3, 176, 180, 8); c.beam((x, y, 180), (x, y, 189), 1.2, 8)

    # British Museum: the glass roof of the Great Court around the Reading Room
    c.box(-145.5, 1320, 72, 96, 14, 29, 3, 36.5, roof=1, rh=9.5)

    c.box(-106.2, 1266.6, 38, 33, 17.3, 26, 1, -53.5, roof=3, rh=5.5)                            # the portico's pediment
    front_line = COLONNADE
    for (ax, ay), (bx, by) in zip(front_line, front_line[1:]):
        k = max(1, round(math.hypot(bx - ax, by - ay) / 4.2))
        for i in range(k): c.drum(ax + (bx - ax) * i / k, ay + (by - ay) * i / k, .8, 1.9, 17.2, 1, n=8)

    # Centre Point: plant floor and sign on the roof
    c.box(-330.5, 953, 7, 26, 117, 120.5, 5, 15)

    # St Pancras: Barlow's single-span shed, the flat glazed extension, and the red Gothic hotel
    ux, uy = -.459, .888; turn = math.degrees(math.atan2(uy, ux))
    def shed(a, b=0): return -52 + ux * a + uy * b, 2514 + uy * a - ux * b             # a along the platforms, b to the east
    px, py = shed(118); vault(c, px, py, 74, 208, turn, 10, 31, 6, 14)
    px, py = shed(326); c.box(px, py, 200, 100, 0, 15, 8, turn)
    for b in (-36, -18, 0, 18, 36): px, py = shed(326, b); c.box(px, py, 194, 9, 14, 19, 3, turn, roof=3, rh=4)
    t = 24.4; ex, ey = math.cos(math.radians(t)), math.sin(math.radians(t))
    def front(a, b=0): return -112 + ex * a - ey * b, 2464 + ey * a + ex * b             # a eastwards along the main front, b back from the street
    px, py = front(58, 13); c.box(px, py, 104, 15, 26, 39, 6, t, roof=3, rh=12.5)
    for a in range(14, 105, 10): px, py = front(a, 5); c.box(px, py, 4.5, 6, 24, 34, 10, t, roof=3, rh=4)
    c.box(-124, 2447, 14, 54, 26, 37, 6, 14, roof=3, rh=10.5); c.box(-131, 2512, 15, 50, 26, 37, 6, 20, roof=3, rh=10.5)
    def tower(px, py, w, body, top, turn):
        c.box(px, py, w, w, 0, body, 10, turn); c.box(px, py, w + 1.2, w + 1.2, body - 12, body - 10.5, 1, turn); c.box(px, py, w + 1.2, w + 1.2, body, body + 1.5, 1, turn)
        c.box(px, py, w - 1, w - 1, body + 1.5, top, 6, turn, roof=1, rh=top - body - 1.6)
        for k in range(4):
            a = math.radians(turn + 45 + 90 * k); r = w * .7; c.box(px + r * math.cos(a), py + r * math.sin(a), 2.6, 2.6, body - 14, body + 10, 10, turn, roof=1, rh=8)
    px, py = front(107, 7); tower(px, py, 10.5, 56, 82, t)
    for k in range(4):                                                                    # clock faces
        a = math.radians(t + 90 * k); c.box(px + 5.4 * math.cos(a), py + 5.4 * math.sin(a), .8, 6, 47.5, 53.5, 9, t + 90 * k)
    px, py = front(4, 8); tower(px, py, 15, 46, 68, t)

    # Senate House: stepped white tower
    for w, d, lo, h in ((44, 30, 0, 30), (32, 26, 29, 42), (24, 22, 41, 54), (17, 17, 53, 60), (12, 12, 59, 64)): c.box(-276, 1497, w, d, lo, h, 1, 37)

    # Madame Tussauds: the old planetarium's green dome
    c.drum(-2124, 1645, 12.5, 0, 17, 1, n=24); c.drum(-2124, 1645, 12, 16.5, 28, 7, n=24, roof=2, rh=11); c.beam((-2124, 1645, 27.5), (-2124, 1645, 32), .6, 8)

    # Roundhouse: low cone and lantern
    c.drum(-1943, 3918, 25.5, 0, 19, 6, n=24, roof=1, rh=10); c.drum(-1943, 3918, 4, 16, 21.5, 9, n=12, roof=1, rh=2)

    # London Central Mosque: gold dome and minaret
    c.drum(-2831, 2315, 9.5, 9, 15, 9, n=24); c.drum(-2831, 2315, 10, 15, 25, 11, n=24, roof=2, rh=9.5); c.beam((-2831, 2315, 24.5), (-2831, 2315, 28), .5, 11)
    c.drum(-2797, 2337, 2.2, 0, 38, 9, n=12); c.drum(-2797, 2337, 3.2, 34, 35.2, 9, n=12); c.drum(-2797, 2337, 2.4, 38, 43, 11, n=12, roof=2, rh=3.5)

    # Paddington: Brunel's three spans and the fourth
    t = -47; ax, ay = math.cos(math.radians(t)), math.sin(math.radians(t))
    for off, w, top in ((-36, 21, 15), (-10, 31, 18), (16, 21, 15), (43, 32, 18)): vault(c, -3628 - ay * off, 956 + ax * off, w - 1, 205, t, 8, top, 6, 16)

    # All Souls, Langham Place: round porch and needle spire
    c.drum(-1268, 1134, 7, 0, 13.8, 1, n=16); c.drum(-1268, 1134, 4.6, 13.8, 21, 1, n=16); c.drum(-1268, 1134, 3.6, 21, 45, 1, n=12, roof=1, rh=23)

    # Lord's: the raised white Media Centre, the Mound Stand's tents
    for dx, dy in ((-9, 11), (7, -9)): c.box(-3278 + dx, 2416 + dy, 4, 6, 0, 17, 9, -51)
    c.box(-3278, 2416, 40, 14, 16, 26, 9, -51); c.box(-3280.5, 2414, 36, 12, 18.5, 24, 4, -51)
    for i in range(6): c.box(-3305 + i * 9, 2292 + i * 7.6, 11, 11, 16, 24, 9, 40, roof=1, rh=7.5)

    # King's Cross gasholders: three iron frames around round blocks of flats
    for x, y, r, h in ((-213, 3212, 18.5, 27), (-196.5, 3246.5, 14.5, 24), (-235.5, 3250.5, 20, 36)):
        c.drum(x, y, r - 3, 0, h - 1, 5, n=24); p = [(x + r * math.cos(i * math.pi / 8), y + r * math.sin(i * math.pi / 8)) for i in range(17)]
        for u, v in p[:16]: c.beam((u, v, 0), (u, v, h + 3), .9, 6)
        for f in (.36, .68, 1): c.path([(u, v, (h + 2.6) * f) for u, v in p], .7, 6)

    # Snowdon Aviary at the zoo: leaning steel tetrahedra
    x, y, t = -2209, 3133, math.radians(20); q = lambda u, v, z: (x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t), z)
    for s in (-1, 1):
        top = [q(s * 15, -5, 24), q(s * 15, 5, 24)]
        for a in (q(s * 24, -9, 0), q(s * 24, 9, 0), q(s * 6, -9, 0), q(s * 6, 9, 0)):
            for b in top: c.beam(a, b, .5, 8)
        c.beam(top[0], top[1], .5, 8)
    for v in (-5, 5): c.curve(q(-15, v, 24), q(15, v, 24), 15, .35, 8)
