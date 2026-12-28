class Project {
  final String id;
  final String userId;
  final String name;
  final String projectType;
  final String? technology;
  final String? subtype;
  final String? coverImage;
  final String status;
  final double lat;
  final double lng;
  final String address;
  final String province;
  final double capacityMw;
  final List<String> tags;
  final DateTime createdAt;
  final String? countryCode;

  Project({
    required this.id,
    required this.userId,
    required this.name,
    required this.projectType,
    required this.status,
    required this.lat,
    required this.lng,
    required this.address,
    required this.province,
    required this.capacityMw,
    required this.tags,
    required this.createdAt,
    this.countryCode,
    this.technology,
    this.subtype,
    this.coverImage,
  });

  factory Project.fromJson(Map<String, dynamic> json) {
    return Project(
      id: json['id'] ?? '',
      userId: json['userId'] ?? json['user_id'] ?? '',
      name: json['name'] ?? '',
      projectType: (json['projectType'] ?? json['project_type'] ?? json['technology'] ?? json['type'] ?? '').toString(),
      technology: (json['technology'] ?? json['projectType'] ?? json['type'])?.toString(),
      subtype: json['subtype']?.toString(),
      coverImage: (json['coverImage'] ?? json['cover_image'])?.toString(),
      status: json['status'] ?? 'operating',
      lat: (json['lat'] ?? 0.0).toDouble(),
      lng: (json['lng'] ?? 0.0).toDouble(),
      address: json['address'] ?? '',
      province: json['province'] ?? '',
      capacityMw: (json['capacityMw'] ?? 0.0).toDouble(),
      tags: List<String>.from(json['tags'] ?? []),
      countryCode: (json['country_code'] ?? json['countryCode'])?.toString(),
      createdAt: DateTime.parse(
        json['createdAt'] ?? json['created_at'] ?? DateTime.now().toIso8601String(),
      ),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'userId': userId,
      'name': name,
      'projectType': projectType,
      'status': status,
      'lat': lat,
      'lng': lng,
      'address': address,
      'province': province,
      'capacityMw': capacityMw,
      'tags': tags,
      'createdAt': createdAt.toIso8601String(),
    };
  }

  String get projectTypeLabel {
    switch (projectType) {
      case 'solar_pv':
        return '光伏';
      case 'wind':
        return '风电';
      case 'storage':
        return '储能';
      case 'hybrid':
        return '混合';
      default:
        return projectType;
    }
  }

  String get statusLabel {
    switch (status) {
      case 'draft':
        return '草稿';
      case 'planning':
        return '规划中';
      case 'construction':
        return '建设中';
      case 'operating':
        return '运营中';
      case 'retired':
        return '已退役';
      default:
        return status;
    }
  }
}
