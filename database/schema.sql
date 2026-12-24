-- ไม่ต้องรันเอง ใช้คำสั่ง python -m server.setup_db ซึ่งสร้างตารางและใส่ข้อมูลตัวอย่างให้
create table shop (
  id smallint primary key default 1 check (id = 1),
  name text not null,
  tagline text not null default '',
  story text not null default '',
  phone text not null default '',
  email text not null default '',
  address text not null default '',
  line_url text not null default '',
  facebook_url text not null default '',
  instagram_url text not null default '',
  open_time time not null,
  close_time time not null check (close_time > open_time),
  closed_weekdays smallint[] not null default '{}',  -- 0 = จันทร์ ... 6 = อาทิตย์
  accepting boolean not null default true,
  promptpay text not null default ''
);

create table categories (
  id bigint generated always as identity primary key,
  name text not null,
  color text not null check (color in ('red', 'orange', 'yellow', 'green', 'blue', 'violet'))
);

create table drinks (
  id bigint generated always as identity primary key,
  category_id bigint not null references categories (id),
  name text not null,
  description text not null default '',
  price integer not null check (price >= 0),
  large_extra integer check (large_extra >= 0),  -- null = ไม่มีแก้วใหญ่
  ice_options boolean not null default true,
  image_url text not null default '',
  color_top text not null,
  color_bottom text not null,
  sold_out boolean not null default false,
  active boolean not null default true
);
create index drinks_category_id_idx on drinks (category_id);

create table toppings (
  id bigint generated always as identity primary key,
  name text not null,
  price integer not null check (price >= 0),
  sold_out boolean not null default false,
  active boolean not null default true
);

create table orders (
  id bigint generated always as identity primary key,
  request_id text not null unique,  -- กดสั่งซ้ำได้ออเดอร์เดิม
  code text not null unique,
  order_day date not null,
  queue_no integer not null,
  customer_name text not null,
  phone text not null,
  note text not null default '',
  items jsonb not null,  -- เก็บชื่อและราคา ณ เวลาที่สั่ง
  total integer not null check (total >= 0),
  payment text not null check (payment in ('cash', 'promptpay')),
  payment_status text not null default 'unpaid' check (payment_status in ('unpaid', 'review', 'rejected', 'paid')),
  status text not null default 'pending' check (status in ('pending', 'making', 'ready', 'done', 'cancelled')),
  created_at timestamptz not null default now(),
  unique (order_day, queue_no)
);

create table slips (
  order_id bigint primary key references orders (id) on delete cascade,
  mime text not null,
  content bytea not null check (octet_length(content) <= 1048576)
);

create table images (
  id text primary key,
  mime text not null,
  content bytea not null check (octet_length(content) <= 1048576)
);
