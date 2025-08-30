"use client";

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Trash2, Plus, ArrowLeft } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';

interface User {
  id: number;
  email: string;
  product_name: string;
}

interface Hashtag {
  id: number;
  tag: string;
  created_at: string;
}

export default function ProfilePage() {
  const [user, setUser] = useState<User | null>(null);
  const [hashtags, setHashtags] = useState<Hashtag[]>([]);
  const [newHashtag, setNewHashtag] = useState('');
  const [productName, setProductName] = useState('');
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const { toast } = useToast();

  useEffect(() => {
    const token = localStorage.getItem('token');
    const userData = localStorage.getItem('user');
    
    if (!token || !userData) {
      router.push('/');
      return;
    }

    const parsedUser = JSON.parse(userData);
    setUser(parsedUser);
    setProductName(parsedUser.product_name);
    
    loadHashtags();
  }, []);

  const apiCall = async (url: string, options: RequestInit = {}) => {
    const token = localStorage.getItem('token');
    const response = await fetch(`http://localhost:5000${url}`, {
      ...options,
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json',
        ...options.headers
      }
    });

    if (response.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      router.push('/');
      return null;
    }

    return response.json();
  };

  const loadHashtags = async () => {
    const data = await apiCall('/hashtags');
    if (data) setHashtags(data.hashtags);
  };

  const updateProfile = async () => {
    setLoading(true);
    const data = await apiCall('/me', {
      method: 'PUT',
      body: JSON.stringify({ product_name: productName })
    });

    if (data) {
      setUser(data.user);
      localStorage.setItem('user', JSON.stringify(data.user));
      toast({
        title: "Success",
        description: "Profile updated successfully"
      });
    }
    setLoading(false);
  };

  const addHashtag = async () => {
    if (!newHashtag.trim()) return;

    const data = await apiCall('/hashtags', {
      method: 'POST',
      body: JSON.stringify({ tag: newHashtag.trim() })
    });

    if (data) {
      setHashtags([...hashtags, data.hashtag]);
      setNewHashtag('');
      toast({
        title: "Success",
        description: "Hashtag added successfully"
      });
    }
  };

  const deleteHashtag = async (hashtagId: number) => {
    const data = await apiCall(`/hashtags/${hashtagId}`, {
      method: 'DELETE'
    });

    if (data) {
      setHashtags(hashtags.filter(h => h.id !== hashtagId));
      toast({
        title: "Success",
        description: "Hashtag removed successfully"
      });
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    router.push('/');
  };

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex justify-between items-center">
          <div className="flex items-center gap-4">
            <Button variant="outline" onClick={() => router.back()}>
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Profile Settings</h1>
              <p className="text-gray-600">Manage your account and monitoring settings</p>
            </div>
          </div>
          <Button variant="destructive" onClick={logout}>
            Logout
          </Button>
        </div>
      </div>

      <div className="px-6 py-6 max-w-4xl mx-auto space-y-6">
        {/* Profile Information */}
        <Card>
          <CardHeader>
            <CardTitle>Profile Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={user.email}
                disabled
                className="mt-1 bg-gray-50"
              />
            </div>

            <div>
              <Label htmlFor="product_name">Product/Brand Name</Label>
              <Input
                id="product_name"
                type="text"
                value={productName}
                onChange={(e) => setProductName(e.target.value)}
                className="mt-1"
              />
            </div>

            <Button onClick={updateProfile} disabled={loading}>
              {loading ? 'Updating...' : 'Update Profile'}
            </Button>
          </CardContent>
        </Card>

        {/* Hashtag Management */}
        <Card>
          <CardHeader>
            <CardTitle>Monitoring Hashtags</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-2">
              <Input
                placeholder="Enter hashtag (e.g. #mybrand)"
                value={newHashtag}
                onChange={(e) => setNewHashtag(e.target.value)}
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    addHashtag();
                  }
                }}
              />
              <Button onClick={addHashtag}>
                <Plus className="w-4 h-4 mr-2" />
                Add
              </Button>
            </div>

            {hashtags.length > 0 ? (
              <div className="space-y-2">
                <p className="text-sm text-gray-600">Currently monitoring {hashtags.length} hashtag{hashtags.length !== 1 ? 's' : ''}:</p>
                <div className="flex flex-wrap gap-2">
                  {hashtags.map((hashtag) => (
                    <Badge key={hashtag.id} variant="secondary" className="flex items-center gap-2">
                      {hashtag.tag}
                      <Trash2 
                        className="w-3 h-3 cursor-pointer hover:text-red-600" 
                        onClick={() => deleteHashtag(hashtag.id)}
                      />
                    </Badge>
                  ))}
                </div>
              </div>
            ) : (
              <p className="text-gray-500 text-center py-4">
                No hashtags configured. Add some hashtags to start monitoring.
              </p>
            )}
          </CardContent>
        </Card>

        {/* Account Actions */}
        <Card>
          <CardHeader>
            <CardTitle className="text-red-600">Danger Zone</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex justify-between items-center p-4 border border-red-200 rounded-lg bg-red-50">
              <div>
                <h3 className="font-medium text-red-800">Logout</h3>
                <p className="text-sm text-red-600">Sign out of your account</p>
              </div>
              <Button variant="destructive" onClick={logout}>
                Logout
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}